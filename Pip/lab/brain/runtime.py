"""Local XTiny inference. We keep the original checkpoint immutable."""
import hashlib
from pathlib import Path

import numpy as np
import torch
from torch import nn

BASE = "57b0999d1c163b94de88ecc70562335cf16bbb06eb00045925e2d22d3e54a304"
CONFIG = "4216eee2d228796e5fb1a997e6bd32ad3995369b46a2864a93559e411a5667fb"
CUES = ("story", "math", "wave", "sway", "bow")
SKILLS = ("g1_deploy", "g1_moves", "sonic_k1", "codance", "microduck", "walk_these_ways", "rl_sar", "qwen", "ace", "intent")

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def validate(x, positions):
    if x.ndim != 3 or x.shape[2] != 1600 or not 2 <= x.shape[1] <= 128:
        raise ValueError("Require 8-second, 200 Hz channel windows")
    if (positions.shape != (x.shape[1], 3) or not np.isfinite(positions).all()
            or np.abs(positions).max() > .25 or len(np.unique(positions, axis=0)) != len(positions)):
        raise ValueError("Check MNI305 electrode positions in metres")
    if (not len(x) or not np.isfinite(x).all() or np.abs(x).max() > 20
            or x.std(-1).min() < .01 or x.std(-1).max() > 5
            or (np.abs(x) >= 19.99).mean(-1).max() > .01):
        raise ValueError("Missing, flat, clipped or unscaled window")

class Encoder:
    def __init__(self, folder, extra=0, device="cpu"):
        from universal_brain import load_encoder
        folder = Path(folder)
        if digest(folder/"model.safetensors") != BASE or digest(folder/"config.json") != CONFIG:
            raise ValueError("Unexpected base revision")
        if not 0 <= extra <= 128:
            raise ValueError("Expansion bound")
        self.net = load_encoder(str(folder), device="eeg", progress=False).eval()
        self.block = self.net.model.encoder.layers["5"]
        self.ff = self.block.feed_forward
        self.base = self.ff.w2.weight.detach().cpu().clone()
        if self.base.shape != (128, 512):
            raise ValueError("Incompatible XTiny model")
        self.extra = extra
        self.device = device
        self.net.to(device)

    @torch.no_grad()
    def widen(self):
        # TABULARASA growth rule. Old columns stay identical. Added output starts at zero.
        n = self.extra
        if not n:
            return
        if self.ff.w2.in_features != 512:
            raise RuntimeError("already expanded")
        gen = torch.Generator().manual_seed(748)
        for name in ("w1", "w3", "w2"):
            w = getattr(self.ff, name).weight.detach().cpu()
            if name == "w2":
                new = torch.cat((w, torch.zeros(128, n)), dim=1)
                self.base = new.clone()
            else:
                new = torch.cat((w, torch.randn((n,128), generator=gen)*w.std()))
            op = nn.Linear(new.shape[1], new.shape[0], bias=False)
            op.weight.copy_(new)
            setattr(self.ff, name, op.to(self.device).eval())

    @torch.no_grad()
    def set_delta(self, d):
        if d.shape != self.base.shape or not torch.isfinite(d).all():
            raise ValueError("Invalid delta")
        self.ff.w2.weight.copy_(self.base + d.cpu().float())

    @torch.inference_mode()
    def measure(self, x, positions):
        validate(x, positions)
        outputs = []
        pos = torch.tensor(positions, dtype=torch.float32, device=self.device)
        cache = {}
        def record_keys(mod, args, result):
            cache["keys"] = args[0]
        def record_h(mod, args, result):
            cache["h"] = result
        handles = [self.ff.w2.register_forward_hook(record_keys), self.block.register_forward_hook(record_h)]
        try:
            for start in range(0, len(x), 8):
                batch = torch.tensor(x[start:start+8], dtype=torch.float32, device=self.device)
                count = len(batch)
                cache.clear()
                self.net(x=batch, channel_positions=pos[None].repeat(count,1,1))
                outputs.append(tuple(cache[name].reshape(count,-1,cache[name].shape[-1]).mean(1).cpu().clone()
                                     for name in ("keys", "h")))
        finally:
            for handle in handles:
                handle.remove()
        k, h = (torch.cat(v).float() for v in zip(*outputs))
        if not torch.isfinite(k).all() or not torch.isfinite(h).all():
            raise ValueError("Nonfinite features")
        return k.clone(), h.clone()

class Student:
    """No donor imports, only the original XTiny, its delta and numeric readouts."""
    def __init__(self, folder, checkpoint, device="cpu"):
        with np.load(checkpoint, allow_pickle=False) as f:
            self.a = {k: v.copy() for k,v in f.items()}
        if self.a["base"].item() != BASE:
            raise ValueError("Invalid checkpoint identity")
        self.encoder = Encoder(folder, int(self.a["extra"]), device)
        self.encoder.widen()
        self.encoder.set_delta(torch.from_numpy(self.a["delta"]))
        self.names = tuple(k for k in SKILLS if k+"_back" in self.a)
        self.synthetic = bool(self.a["synthetic"])

    def features(self, x, positions):
        if positions.shape != self.a["positions"].shape or not np.allclose(positions, self.a["positions"], atol=1e-6):
            raise ValueError("Calibration montage mismatch")
        return self.encoder.measure(x, positions)[1].numpy()

    def predict(self, h, name):
        a = self.a
        s, n = a[name+"_slice"]
        z = h[:,s:s+n] - a[name+"_center"]
        return z @ a[name+"_back"] + a[name+"_mean"]

    def cue(self, h):
        if "intent" not in self.names:
            return "stop", 0.
        y = self.predict(h, "intent")[0]
        if not np.isfinite(y).all() or y.shape != (5,):
            return "stop", 0.
        i = int(y.argmax())
        ideal = np.eye(5)[i]
        margin = float(min(1., y[i]-np.partition(y, -2)[-2]))
        if np.linalg.norm(ideal-y) > .40 or margin < .55:
            return "stop", 0.
        return CUES[i], margin
