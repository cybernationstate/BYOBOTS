"""Offline policy adapters. Outputs are research vectors, never joint commands."""
from pathlib import Path
import numpy as np
from models.motion import decode

LAYOUT = {
    "g1_deploy": ((1,380), 23),
    "g1_moves": ((1,160), 29),
    "sonic_k1": ((1,1220), 22),
    "microduck": ((1,50,63), 1),
}

class Policy:
    def __init__(self, name, folder):
        import onnxruntime as ort
        self.shape,self.size = LAYOUT[name]
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(Path(folder)/(name+".onnx")),
                      sess_options=opts, providers=["CPUExecutionProvider"])
        self.input, = self.model.get_inputs()
        if self.input.type != "tensor(float)" or tuple(self.input.shape[1:]) != self.shape[1:]:
            raise ValueError("Policy signature changed")

    def __call__(self, a):
        a = np.asarray(a, dtype=np.float32)
        if a.shape != self.shape or not np.isfinite(a).all():
            raise ValueError("Invalid observation")
        v = self.model.run(None, {self.input.name:a})[0].reshape(-1)
        if len(v) != self.size or not np.isfinite(v).all():
            raise ValueError("Invalid output")
        return v

class CoDance:
    def __init__(self, folder):
        self.clip = decode("codance", (Path(folder)/"codance.npz").read_bytes())

    def __call__(self, phase):
        if not 0 <= phase <= 1:
            raise ValueError("Invalid phase")
        return self.clip[round(phase*(len(self.clip)-1))].astype("float32")


TRACED={"walk_these_ways":2100, "rl_sar":270}
class TracedPolicy:
    def __init__(self,name,quad,weights):
        from quadruped.bridge import Bridge
        self.name=name
        self.runner=Bridge(quad,weights)
    def __call__(self,history):
        return self.runner.policy(self.name,history)
