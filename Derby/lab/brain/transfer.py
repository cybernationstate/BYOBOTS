"""Offline, scoped teacher transfer. Never run online while controlling equipment."""
import argparse
import json
import os
from pathlib import Path
import numpy as np
import torch
from .alignment import WhitenedProcrustesMap
from .woodbury_solver import solve_delta
from .runtime import BASE, SKILLS, Encoder, Student, digest

ERROR_LIMIT = .22
DRIFT_LIMIT = .055
PATIENCE = 3
EPS = .002
MAX_ROUNDS = 16

def relative(y, yhat, mean):
    return float((y-yhat).norm() / (y-mean).norm().clamp_min(1e-7))

def passed(before, after, drift, correct, idle):
    return (np.isfinite([before,after,drift]).all().item() and after <= ERROR_LIMIT
            and after < .8*before and drift <= DRIFT_LIMIT and correct >= .95 and idle == 0)

def load_pairs(path):
    with np.load(path, allow_pickle=False) as f:
        a = {k: v.copy() for k,v in f.items()}
    split = a["split"]
    n = len(a["x"])
    if (split.shape != (n,) or a["session"].shape != (n,) or set(split) != set(range(5))
            or min(np.count_nonzero(split == i) for i in range(5)) < 10):
        raise ValueError("Need independent train, tuning, test, background and retention sessions")
    if not np.issubdtype(a["session"].dtype, np.integer):
        raise ValueError("Use integer session IDs")
    if any(len(set(split[a["session"] == s])) != 1 for s in set(a["session"])):
        raise ValueError("Session leak")
    import hashlib
    seen = {}
    for i,x in enumerate(a["x"]):
        key = hashlib.sha256(np.ascontiguousarray(x,dtype="float32")).digest()
        if seen.setdefault(key, split[i]) != split[i]:
            raise ValueError("Duplicate window in different splits")
    if a["synthetic"].dtype != bool or a["synthetic"].ndim != 0:
        raise ValueError("Declare synthetic as one Boolean")
    for name in SKILLS:
        if name not in a:
            continue
        y = a[name]
        if (y.ndim != 2 or y.shape[0] != n or not 1 <= y.shape[1] <= 4096
                or not np.isfinite(y).all()):
            raise ValueError("Invalid donor tensor")
        if name == "intent":
            labels = y[split <= 2]
            if (y.shape[1] != 5 or not np.all((labels==0)|(labels==1)) or not np.all(labels.sum(1)==1)
                    or any(y[split == i].sum(0).min() < 2 for i in range(3))):
                raise ValueError("Need all five calibrated intents in each active split")
    return a

def align(y, h, rank):
    # Recipient anchors use the unedited training split only. Keep these axes fixed.
    train = h - h.mean(0)
    u,_,_ = torch.linalg.svd(train, full_matrices=False)
    anchors = u[:,:rank] * (.55 * len(h)**.5)
    link = WhitenedProcrustesMap(y,anchors,rank=rank,alpha=1.)
    inv = torch.linalg.pinv(link.M)
    return link.map_full(y), inv

def train(folder, pairs, out, budget=20, extra=32, consent=False):
    torch.manual_seed(748)
    data = load_pairs(pairs)
    if not data["synthetic"] and not consent:
        raise ValueError("Local recording requires adult consent")
    if not 1 <= budget <= 128:
        raise ValueError("Invalid feature budget")
    out = Path(out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    x,pos = data["x"],data["positions"]
    tr,va,te,bg,hold = [torch.from_numpy(data["split"] == i) for i in range(5)]
    model = Encoder(folder, extra)
    control = model.measure(x[:8],pos)[1]
    model.widen()
    k,h = (v.clone() for v in model.measure(x,pos))
    no_op = float((h[:8]-control).abs().max())
    if no_op > 2e-5:
        raise RuntimeError("Non-preserving growth")
    original = model.base.clone()
    delta = torch.zeros_like(original)
    meta = dict(base=BASE, synthetic=data["synthetic"], extra=extra, positions=pos)
    report = dict(protocol=1, base=BASE, dataset=digest(pairs), synthetic=bool(data["synthetic"]),
                  splits=[int(v.sum()) for v in (tr,va,te,bg,hold)], layer="encoder.layers.5.feed_forward.w2",
                  before_shape=[128,512], after_shape=list(original.shape), growth_linf=no_op,
                  rank_budget=budget, tasks={}, thresholds=dict(nrmse=ERROR_LIMIT,
                  background_drift=DRIFT_LIMIT, min_improvement_fraction=.2, min_cue_accuracy=.95,
                  max_false_cues=0, plateau=EPS, patience=PATIENCE, round_cap=MAX_ROUNDS))
    used = 0
    B = k[bg].T/(int(bg.sum())**.5)
    # Protect background and task-independent anchor keys. Validation/test never enter the solve.
    reg = max(1e-4, float(B.square().sum()/len(B))*5*.05)
    for name in SKILLS:
        if name not in data:
            continue
        y = torch.tensor(data[name], dtype=torch.float32)
        mu = y[tr].mean(0)
        rank = min(4,int(torch.linalg.matrix_rank(y[tr]-mu)))
        if rank == 0 or used+rank > budget:
            report["tasks"][name] = {"state":"keep", "reason":"constant or exceeds remaining capacity"}
            continue
        target, back = align(y[tr],h[tr],rank)
        idx = slice(used, used+rank)
        center = h[tr,idx].mean(0)
        def error(mask, dw):
            projected = h[mask,idx] + k[mask] @ dw.T - center
            return relative(y[mask], projected @ back + mu, mu)
        candidate = delta[idx].clone()
        best = candidate.clone()
        score = error(va, candidate)
        history = [score]
        stale = 0
        for _ in range(MAX_ROUNDS):
            residual = (target + center - h[tr,idx] - k[tr] @ candidate.T)*.8
            update = solve_delta(k[tr].T.double(), residual.T.double(), B.double(),
                                 lam=5., mu=reg).float()
            candidate += update
            attempt = error(va,candidate)
            if not np.isfinite(attempt):
                raise ValueError("Diverged")
            history.append(attempt)
            stale = stale+1 if attempt >= score-EPS else 0
            if attempt < score:
                best, score = candidate.clone(), attempt
            if stale >= PATIENCE:
                break
        delta[idx] = best
        meta.update({name+"_center":center.numpy(),name+"_back":back.numpy(),
                     name+"_mean":mu.numpy(),name+"_slice":np.array([used,rank])})
        report["tasks"][name] = dict(rank=rank, val_nrmse=history,
                                      plateau=stale>=PATIENCE, state="pending")
        used += rank
    if not used:
        raise ValueError("No usable donor tasks")
    report["rank_used"] = used
    report["delta_l2"] = float(delta.norm())
    report["capacity"] = ("feature budget" if used==budget else
                          "validation plateau" if all(v.get("plateau") for v in report["tasks"].values()) else "open")
    # Write once. Never replace the source. Reload on a fresh encoder before scoring.
    path=out/"student.npz"
    with path.open("xb") as f:
        np.savez_compressed(f, **meta, delta=delta.numpy())
    del model
    student = Student(folder,path)
    fresh = torch.tensor(student.features(x,pos))
    check = float((fresh - (h + k @ delta.T)).abs().max())
    if check > 5e-5:
        raise RuntimeError("Projection disagrees with full forward")
    drift = float((fresh[hold]-h[hold]).norm()/h[hold].norm())
    report.update(reload_max_error=check, retention_relative_drift=drift, checkpoint=digest(path))
    for name in student.names:
        task = report["tasks"][name]
        y = torch.tensor(data[name],dtype=torch.float32)
        before,after = [relative(y[te],torch.tensor(student.predict(v[te].numpy(),name)),y[tr].mean(0))
                        for v in (h,fresh)]
        acc,idle = 1.,0
        if name == "intent":
            from .runtime import CUES
            labels = [CUES[int(i)] for i in y[te].argmax(1)]
            pred = [student.cue(v[None].numpy())[0] for v in fresh[te]]
            acc = sum(a==b for a,b in zip(labels,pred))/len(labels)
            idle = sum(student.cue(v[None].numpy())[0]!="stop" for v in fresh[hold])
            task.update(accepted_accuracy=acc, false_cues=idle)
        ok = passed(before,after,drift,acc,idle)
        saturated = used==budget or task["plateau"]
        task.update(test_before=before, test_after=after,
                    state="student" if ok and saturated else "keep")
    tmp = out/".report"
    tmp.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    os.replace(tmp,out/"report.json")
    print(json.dumps(report["tasks"], indent=1))
    return report

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("base")
    p.add_argument("pairs")
    p.add_argument("out")
    p.add_argument("--budget",type=int,default=20)
    p.add_argument("--extra",type=int,default=32)
    p.add_argument("--adult-consent",action="store_true")
    a=p.parse_args()
    train(a.base,a.pairs,a.out,a.budget,a.extra,a.adult_consent)
