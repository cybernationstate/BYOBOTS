"""Preprocess a local adult research session. The producer retains capture timestamps."""
from pathlib import Path
import tempfile
import numpy as np
from .runtime import validate

def windows(base, recording, starts):
    from universal_brain import load_processor
    convert=load_processor(str(base),device="eeg")
    data=convert(recording,starts=starts,duration=8.)
    x=data["x"].detach().cpu().numpy()
    p=data["channel_positions"].detach().cpu().numpy()
    if not np.allclose(p,p[0]):
        raise ValueError("Montage changed during session")
    validate(x,p[0])
    return x,p[0]

def submit(folder,x,positions,end_ms,*,adult_consent=False):
    """Publish only a fresh single window. Call with the actual end of acquisition."""
    import os,time
    folder=Path(folder)
    if not adult_consent or not 0<=time.monotonic_ns()//1_000_000-end_ms<=2500:
        raise PermissionError("Consent and current signal required")
    if len(x)!=1:
        raise ValueError("Use one window")
    validate(x,positions)
    folder.mkdir(exist_ok=True,mode=0o700)
    if folder.stat().st_uid!=os.getuid() or folder.stat().st_mode & 0o077:
        raise PermissionError("Owner-private inbox only")
    with tempfile.TemporaryDirectory(dir=folder) as d:
        p=Path(d)/"new.npz"
        np.savez(p,x=x,positions=positions,end_ms=end_ms)
        p.replace(folder/"window.npz")
