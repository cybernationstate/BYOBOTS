"""Headless verification, no field controller. The reference robot keeps its original dynamics."""
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import mujoco as mj
from .bridge import NAMES,source

def go2(root):
    doc=ET.fromstring(source(root,10))
    # Only strip visual OBJ meshes. Keep original inertia, limits, joints and collision shapes.
    for parent in list(doc.iter()):
        for child in list(parent):
            if child.tag=="mesh" or child.get("mesh"):
                parent.remove(child)
    ET.SubElement(doc.find("worldbody"),"geom",type="plane",size="3 3 .1")
    return mj.MjModel.from_xml_string(ET.tostring(doc,encoding="unicode"))

def run(model,reference,seconds=2.):
    d=mj.MjData(model)
    if reference:
        mj.mj_resetDataKeyframe(model,d,0)
    assert model.nu==12 and model.nq==19 and model.nv==18
    joints=[model.joint(n).id for n in NAMES]
    qi=model.jnt_qposadr[joints]
    vi=model.jnt_dofadr[joints]
    assert qi.tolist()==list(range(7,19))
    idx=[joints.index(int(j)) for j in model.actuator_trnid[:,0]]
    init=d.qpos[qi].copy()
    steps=round(seconds/model.opt.timestep)
    for i in range(steps):
        if reference:
            tau=45*(init-d.qpos[qi])-2*d.qvel[vi]
            d.ctrl[:]=tau[idx]
        else:
            d.ctrl[:]=0.
        mj.mj_step(model,d)
        if not np.isfinite(d.qpos).all() or d.qpos[2]<.15:
            raise ValueError("Unstable hold")
    assert d.ncon>=4 and abs(d.time-seconds)<.003
    if any(int(w.number) for w in d.warning):
        raise ValueError("MuJoCo warning")
    return dict(steps=steps,seconds=round(d.time,4),height_m=float(d.qpos[2]),contacts=d.ncon,
                max_end_joint_error=float(abs(d.qpos[qi]-init).max()),actuator_order=idx)

