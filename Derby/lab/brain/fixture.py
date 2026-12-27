"""Reproducible method check. Synthetic coded waves and policy probes, no people."""
import argparse
from pathlib import Path
import numpy as np
from .policies import LAYOUT, Policy, CoDance, TRACED, TracedPolicy

def generate(folder, dest, seed=197, quad=None, weights=None, pilot=False):
    rng = np.random.default_rng(seed)
    positions = np.array([[-.05,.03,.05],[.05,.03,.05],[-.04,-.06,.06],[.04,-.06,.06]], np.float32)
    x, intents, sessions = [], [], []
    t = np.arange(1600)/200
    # Different phase, gain, channel noise and frequency jitter per trial.
    for session,n in enumerate([6,6,5,6,4,5] if pilot else [25,25,12,20,10,12]):
        for label in range(5):
            for _ in range(n):
                f = [4,9,15,24,37][label]+rng.uniform(-.08,.08)
                w = np.sin((2*np.pi*f*t)[None,:]+rng.uniform(0,6.28,(4,1)))
                if session in [4,5]:
                    w = rng.normal(size=w.shape)
                x.append(rng.uniform(.87,1.13,(4,1))*w + .14*rng.normal(size=w.shape))
                sessions.append(session)
                intents.append(label)
    intent = np.eye(5,dtype="float32")[intents]
    data = dict(x=np.float32(x), positions=positions, session=np.array(sessions),
                split=np.array([0,0,1,2,3,4])[sessions], intent=intent, synthetic=True)
    for name,(shape,_) in LAYOUT.items():
        policy = Policy(name,folder)
        probes = rng.normal(0,.34,(5,*shape))
        # This test teaches five input/output associations per model.
        data[name] = np.stack([policy(probes[i] + rng.normal(0,.002,shape)) for i in intents])
        del policy
    clip = CoDance(folder)
    data["codance"] = np.stack([clip((i+.5)/5.) for i in intents])
    if quad and weights:
        for name,size in TRACED.items():
            fn=TracedPolicy(name,quad,weights)
            probes=rng.normal(0,.23,(5,size))
            data[name]=np.stack([fn(probes[i]+rng.normal(0,.001,size)) for i in intents])
    with Path(dest).open("xb") as f:
        np.savez_compressed(f, **data)
    print("synthetic", {k:v.shape for k,v in data.items() if k in (*LAYOUT,"codance","x")})

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("donors")
    p.add_argument("out")
    p.add_argument("--seed",type=int,default=197)
    p.add_argument("--quad")
    p.add_argument("--weights")
    p.add_argument("--pilot",action="store_true")
    a=p.parse_args()
    generate(a.donors,a.out,a.seed,a.quad,a.weights,a.pilot)

