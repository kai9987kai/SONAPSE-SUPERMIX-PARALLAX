"""Evaluator-only maps, truth and exogenous schedules. No imports from the policy."""
from __future__ import annotations
import copy
import random
import sys

import numpy as np
from .io import PILOT, canonical, digest

if str(PILOT) not in sys.path:
    sys.path.insert(0,str(PILOT))
from apex.world import generate, Batch
from ascent.env import GridWorld, bfs_dist

PRIMARY=("persistent","random","structured","scene")
MISMATCH=("delay","missing","flicker","false_wall","mid_swap")


def stream(seed, key, idx=0):
    """Independent deterministic namespaces without Python's process salt."""
    return int(digest(canonical([int(seed),key,idx]))[:16],16)


def source_hash(layout):
    return digest(canonical(dict(shape=[len(layout.rows),len(layout.rows[0])],
             walls=layout.rows,points=layout.points,topology=layout.family)))


def target_hash(w,family):
    return digest(canonical(dict(shape=list(w.walls.shape),
        walls=np.packbits(w.walls).tobytes().hex(),start=w.start,
        resources=sorted(w.res0),topology=family)))


def maze(w):
    """Held-out winding corridors with cycles. Retain native step, view and horizon."""
    rng=random.Random(stream(w.seed,"maze"))
    y0=x0=1
    walls=np.ones((13,13),bool)
    stack=[(y0,x0)]
    walls[y0,x0]=False
    while stack:
        y,x=stack[-1]
        pool=[(a,b) for a,b in ((y-2,x),(y+2,x),(y,x-2),(y,x+2))
              if 0<a<12 and 0<b<12 and walls[a,b]]
        if not pool:
            stack.pop()
            continue
        a,b=rng.choice(pool)
        walls[(y+a)//2,(x+b)//2]=walls[a,b]=False
        stack.append((a,b))
    for y in range(1,12):
        for x in range(1,12):
            if (x+y)%2==1 and walls[y,x] and rng.random()<.35:
                walls[y,x]=False
    chosen=rng.sample([(int(a),int(b)) for a,b in np.argwhere(~walls)],6)
    w.walls=walls
    w.start=w.pos=chosen[0]
    w.res0=frozenset(chosen[1:])
    w.res=set(w.res0)
    return w


def target(seed,family="rect"):
    if family not in ("rect","maze"):
        raise ValueError(family)
    w=GridWorld(seed)
    return maze(w) if family=="maze" else w


def event(w,seed):
    """Nearest interior wall to the initial position. No access to a live trajectory."""
    pool=[(int(y+1),int(x+1)) for y,x in np.argwhere(w.walls[1:-1,1:-1])]
    if not pool:
        raise ValueError("no door")
    rng=random.Random(seed)
    rng.shuffle(pool)
    y,x=w.start
    point=min(pool,key=lambda cell:abs(cell[0]-y)+abs(cell[1]-x))
    if not w.walls[point] or point in w.res0 or point==w.start:
        raise ValueError("door precondition")
    return [rng.randint(2,5),*point]


def conditions(g,extra=True):
    if g["family"]=="ordinary":
        return ["persistent","random","scene","stale_healthy"]+(
                list(MISMATCH) if extra and g["stress"] else [])
    return ["healthy" if g["family"]=="healthy" else "structured"]


def fault(g,regime,t=0):
    if regime in ("healthy","stale_healthy"):
        return 0
    if regime in ("random","structured") or (regime=="mid_swap" and t>=8):
        return g["other"]
    return g["mask"]


def load_target(g):
    w=target(g["target"],g["topology"])
    if target_hash(w,g["topology"])!=g["target_hash"] or w.fingerprint()!=g["native_target"]:
        raise ValueError("target drift")
    return w


class Timeline:
    """Separate evaluator state. Noise is keyed to tick and sensor cell before acting."""
    __slots__=("base","g","regime","original","alternate","noise","door")

    def __init__(self, g, regime, base=None):
        self.g,self.regime=g,regime
        self.base=load_target(g) if base is None else base
        self.original=np.array([(fault(g,regime)>>i)&1 for i in range(25)],np.int8)
        self.alternate=np.array([(g["other"]>>i)&1 for i in range(25)],np.int8)
        self.door=g["door"] if regime=="scene" else None
        self.noise=None
        if regime in ("missing","flicker","false_wall"):
            r=np.random.default_rng(stream(g["event"],regime))
            self.noise=r.random((60,25)) < {"missing":.1,"flicker":.05,"false_wall":.08}[regime]

    def reset(self):
        w=copy.copy(self.base)
        w.res=set(w.res0)
        w.walls=w.walls.copy()
        return w

    def view(self,w,previous=None,clean=False):
        t=w.t
        if self.door is not None and self.door[0]==t:
            w.walls[tuple(self.door[1:])]=False
        x=w.obs()
        if not clean:
            mask=self.alternate if self.regime=="mid_swap" and t>=8 else self.original
            x[:25]=x[:25].astype(np.int8)^mask
            if self.regime=="missing":
                x[:25][self.noise[t]]=-1.
            if self.regime=="false_wall":
                x[:25][self.noise[t]]=1.
            if self.regime=="flicker":
                x[:25][self.noise[t]]=1-x[:25][self.noise[t]]
            if self.regime=="delay":
                current=x[:25].copy()
                if previous is not None:
                    x[:25]=previous
                previous=current
        return x.astype("<f4",copy=False).tobytes(),previous


def valid_layout(w):
    reach=bfs_dist(w.walls,w.start)
    return all(reach[cell]>=0 for cell in w.res0)
