"""Bounded, time-limited virtual poses. No physical driver is linked."""
import ctypes as c
import time
import math
import yaml
from .bridge import phase, swing, LEGS, NAMES, Bridge, source
from .assets import check, PROFILES

MODES=("stand","trot","crawl","paw","bow")
PREVIEW={"paw":"wave","bow":"bow","trot":"forward","crawl":"crawl","stand":"stop"}

class Motion:
    def __init__(self,engine,root=None,weights=None):
        self.engine=engine
        self.bridge=None
        self.config=dict(stance_duration=.25,swing_height=.04)
        if root:
            check(root,weights)
            self.bridge=Bridge(root,weights)
            self.config=yaml.safe_load(source(root,7))
        self.solve=engine.lib.foxybot_solve
        self.solve.argtypes=[c.c_int,c.c_double,c.c_double,c.POINTER(c.c_double)]
        self.start("stand")

    def start(self,name):
        if name not in MODES:
            raise ValueError("Unknown dog gait")
        self.active=(name,time.monotonic())

    def state(self,t=None):
        name,begin=self.active
        elapsed=time.monotonic()-begin if t is None else t
        if elapsed>=4 or elapsed<0:
            name="stand"
        ratio=max(0,min(1.,elapsed/.4,(4-elapsed)/.4))
        fade=ratio**2*(3-2*ratio)
        out=[]
        for i,tag in enumerate(LEGS):
            x=z=0.
            if name in ("trot","crawl"):
                stance=self.config["stance_duration"]
                duration=.20
                lag=(0,.5,.5,0)[i]
                if name=="crawl":
                    stance=3*duration
                    lag=(0,.5,.75,.25)[i]
                airborne,u=phase(elapsed,lag,stance,duration)
                x,z=swing(u,.018,self.config["swing_height"]) if airborne else (.018*(1-2*u),0.)
                z+=.010
            if name=="paw" and i==0:
                x,z=.027,.054+.013*math.sin(9*elapsed)
            if name=="bow" and i<2:
                z=.033
            a=(c.c_double*3)()
            if not self.solve(1 if tag[0]=="F" else -1,x*fade,z*fade,a):
                raise ValueError("Unreachable virtual target")
            out.extend(a)
        return dict(gait=name,names=NAMES,positions=out,actuator=False)

    def adapt(self,job):
        if not self.bridge:
            raise ValueError("Supply a verified source directory")
        name=job["source"]
        if name in self.engine.retired:
            raise ValueError("Donor disconnected")
        if name in ("walk_these_ways","rl_sar") and name in self.engine.policy:
            return self.engine.policy[name].runner.inspect(name,job["data"])
        return self.bridge.inspect(name,job["data"])
