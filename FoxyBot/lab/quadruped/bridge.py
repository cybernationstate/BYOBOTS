"""Read-only source interfaces. Canonical order FL, FR, RL, RR, then hip/thigh/calf.
Preserve source zeros, signs, units and validity separately from the FoxyBot poses.
"""
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import yaml
from .assets import LOCK, PROFILES, source, verify

LEGS=("FL","FR","RL","RR")
AXES=("hip","thigh","calf")
NAMES=tuple(f"{leg}_{axis}_joint" for leg in LEGS for axis in AXES)
RIGHT_FIRST=[3,4,5,0,1,2,9,10,11,6,7,8]
SPOT=[f"{leg.lower()}.{axis}" for leg in ("fl","fr","hl","hr") for axis in ("hx","hy","kn")]
REX=[name for leg in ("front_left","front_right","rear_left","rear_right") for name in
     ("motor_"+leg+"_shoulder","motor_"+leg+"_leg","foot_motor_"+leg)]

def vector(x,n):
    y=np.asarray(x,dtype=np.float64)
    if y.shape!=(n,) or not np.isfinite(y).all():
        raise ValueError(f"Expected {n} finite numbers")
    return y

def named(names,positions,order):
    if not all(isinstance(n,str) for n in names) or len(set(names))!=len(names):
        raise ValueError("Ambiguous joints")
    values=dict(zip(names,vector(positions,len(names))))
    return vector([values[n] for n in order],12)

def spot_state(robot_state):
    data=robot_state.kinematic_state.joint_states
    keep=[j for j in data if j.name in SPOT and j.HasField("position")]
    return named([j.name for j in keep],[j.position.value for j in keep],SPOT)

def go2_state(low):
    if len(low.motor_state)!=20:
        raise ValueError("Use Go2 LowState")
    return vector([m.q for m in low.motor_state[:12]],12)[RIGHT_FIRST]

def cheetah_state(msg):
    return {k:vector(getattr(msg,k),12)[RIGHT_FIRST] for k in ("q","qd","p","v","tau_est")}

def opencat(src,skill,frame):
    # Recover an actual Bittle 8-channel walking sequence or 16-channel static posture.
    if skill not in ("balance","sit","rest","trF","wkF"):
        raise ValueError("Unsupported skill")
    block=re.search(r"int8_t\s+"+skill+r"\[\]\s+PROGMEM\s*=\s*\{([^}]+)\}",src)[1]
    raw=[int(t) for t in re.findall(r"-?\d+",block)]
    count,_,_,scale=raw[:4]
    width=16 if count==1 else 8
    if not 0<=frame<count or len(raw)!=4+count*width:
        raise ValueError("Unsupported Bittle frame")
    data=raw[4+frame*width:4+(frame+1)*width][-8:]
    q=np.zeros((4,3))
    q[:,1:]=np.radians(np.array(data).reshape(2,4).T[[0,1,3,2]]*scale)
    return q.ravel()

def doggo(feet):
    # Stanford Doggo's two coaxial hip variables theta and gamma, ordered by caller.
    # Positive sagittal x is the +1 direction. Output is polar linkage state, not serial knees.
    out=[]
    for x,down in vector(feet,8).reshape(4,2):
        radius=math.hypot(x,down)
        if not .072<radius<.252 or down<=0:
            raise ValueError("Unreachable Doggo target")
        theta=math.atan2(x,down)
        gamma=math.acos((.09**2+radius**2-.162**2)/(.18*radius))
        out.extend((0.,theta,gamma))
    return np.array(out)

def minipupper(raw,zero,scale):
    # Firmware 0.0.9 logical ID order, calibrated in radians per native count.
    x,z,k=map(lambda v:vector(v,12),(raw,zero,scale))
    if (abs(k)<1e-10).any():
        raise ValueError("Missing calibration")
    return ((x-z)*k)[RIGHT_FIRST]

def spotmicro(cfg,proportional):
    # Inverse of normalized ROS servo command before PWM-tick conversion.
    values=vector(proportional,12)
    if max(abs(values))>1:
        raise ValueError("Clipped command")
    keys=[leg+"_"+str(i) for leg in ("LF","RF","LB","RB") for i in (1,2,3)]
    return np.radians([cfg[k]["center_angle_deg"]+values[cfg[k]["num"]-1]*cfg["servo_max_angle_deg"]
                       for k in keys])

def mjbots(config,radians):
    data=json.loads(re.sub(r",(\s*[}\]])",r"\1",re.sub(r"//[^\n]*","",config)))
    signs={j["id"]:j.get("sign",1) for j in data["joints"]}
    q=vector(radians,12)
    legs={}
    for row in data["legs"]:
        x,y,_=row["pose_BG"]["translation"]
        tag=("F" if x>0 else "R")+("L" if y>0 else "R")
        ids=[row["ik"][k]["id"] for k in ("shoulder","femur","tibia")]
        legs[tag]=[q[i-1]*signs[i] for i in ids]
    return vector([v for tag in LEGS for v in legs[tag]],12)

def parkour(proprio,scan,explicit,latent,history):
    memory=np.array(history,dtype=float)
    if memory.shape!=(10,53):
        raise ValueError("Expected 10 x 53 history")
    return np.concatenate([vector(proprio,53),vector(scan,132),vector(explicit,9),
                           vector(latent,29),vector(memory.ravel(),530)]).astype(np.float32)

def action_target(raw,rest,scale):
    return vector(rest,12)+vector(raw,12)*vector(scale,12)

def model(folder,name):
    import torch
    path=Path(folder)/name
    item=next(d for d in LOCK["checkpoints"] if Path(d["path"]).name==name)
    verify(path.read_bytes(),item["sha256"],True)
    return torch.jit.load(str(path),map_location="cpu").eval()

class Bridge:
    """One controlled entry point for local calibration data, recorded states and simulation."""
    def __init__(self,root,weights=None):
        self.root=root
        self.weights=weights
        self.cache={}

    def policy(self,name,history):
        import torch
        if not self.weights:
            raise ValueError("No policy weights configured")
        def get(k):
            if k not in self.cache:
                self.cache[k]=model(self.weights,k)
            return self.cache[k]
        with torch.inference_mode():
            if name=="walk_these_ways":
                data=torch.tensor(vector(history,2100),dtype=torch.float32)[None,:]
                z=get("adaptation_module_latest.jit")(data)
                if z.shape!=(1,2):
                    raise ValueError("Unexpected adaptation width")
                act=get("body_latest.jit")(torch.cat([data,z],dim=1))
                # Walk These Ways Go1 built-in reference posture.
                ref=[.1,.8,-1.5,-.1,.8,-1.5,.1,1.,-1.5,-.1,1.,-1.5]
                return action_target(act[0].numpy(),ref,[.125,.25,.25]*4)
            cfg=yaml.safe_load(source(self.root,15,1))["go2/himloco"]
            x=vector(history,270)
            x=torch.tensor(np.clip(x,-cfg["clip_obs"],cfg["clip_obs"]),dtype=torch.float32)[None,:]
            action=get("himloco.pt")(x)[0].numpy()
            action=np.clip(action,cfg["clip_actions_lower"],cfg["clip_actions_upper"])
            return action_target(action,cfg["default_dof_pos"],cfg["action_scale"])

    def adapt(self,name,data):
        if name not in PROFILES:
            raise ValueError("Unknown quadruped")
        s=lambda i,j=0:source(self.root,i,j)
        if name=="opencat":
            return opencat(s(0),data["skill"],data.get("frame",0))
        if name=="doggo":
            return doggo(data["feet"])
        if name=="minipupper":
            return minipupper(data["counts"],data["zero"],data["rad_per_count"])
        if name=="spotmicro":
            return spotmicro(yaml.safe_load(s(3)),data["proportional"])
        if name=="mjbots":
            return mjbots(s(5),data["id_radians"])
        if name=="cheetah":
            return vector(data["q"],12)[RIGHT_FIRST]
        if name=="champ":
            cfg=yaml.safe_load(s(7,1))
            order=[n for k in ("left_front","right_front","left_hind","right_hind") for n in cfg[k][:3]]
            return named(data["names"],data["positions"],order)
        if name=="spot":
            return named(data["names"],data["positions"],SPOT)
        if name=="go2":
            m=data["motor_state"]
            if len(m)!=20:
                raise ValueError("Expected MotorState[20]")
            return vector([v["q"] for v in m[:12]],12)[RIGHT_FIRST]
        if name=="unitree_mujoco":
            # Only named positions. MJCF actuator order differs from qpos order.
            nodes=ET.fromstring(s(10)).find("worldbody").iter("joint")
            order=[j.attrib["name"] for j in nodes]
            return named(order,vector(data["qpos"],19)[7:],NAMES)
        if name=="rex":
            return named(data["names"],data["positions"],REX)
        if name in ("walk_these_ways","rl_sar"):
            return self.policy(name,data["history"])
        if name=="extreme_parkour":
            if "action" in data:
                return vector(data["action"],12)[RIGHT_FIRST]
            return parkour(**data)
        if name=="open_quad":
            return np.array(phase(**data))
        if name=="spot_mini_mini":
            return np.array(swing(**data))
        raise ValueError("Missing adapter")

    def inspect(self,name,data):
        v=self.adapt(name,data)
        if not np.isfinite(v).all():
            raise ValueError("Nonfinite result")
        kind={"doggo":"polar_theta_gamma","open_quad":"swing_flag_and_fraction",
              "spot_mini_mini":"sagittal_xz_metres","extreme_parkour":
              "reindexed_action" if "action" in data else "terrain_observation"}.get(name,"source_joint_radians")
        return dict(source=name,kind=kind,values=v.tolist(),actuator=False,
                    hip_measured=name not in ("opencat","doggo") if len(v)==12 else None)

def phase(t,lag,stance,swing_time):
    # Open-quadruped stride clock. Times in seconds, lag in cycles.
    if not np.isfinite([t,lag,stance,swing_time]).all() or min(stance,swing_time)<=0:
        raise ValueError("Bad phase")
    period=stance+swing_time
    u=(t-lag*period)%period
    return (0,u/stance) if u<=stance else (1,(u-stance)/swing_time)

def swing(u,half_stride,height):
    # SpotMiniMini degree-11 longitudinal/lift curve.
    if not 0<=u<=1 or not 0<=half_stride<=.12 or not 0<=height<=.09:
        raise ValueError("Bad swing parameters")
    w=np.array([math.comb(11,i)*(1-u)**(11-i)*u**i for i in range(12)])
    return (float(w@[-1,-1.4,-1.5,-1.5,-1.5,0,0,0,1.5,1.5,1.4,1])*half_stride,
            float(w@[0,0,.9,.9,.9,.9,.9,1.1,1.1,1.1,0,0])*height)
