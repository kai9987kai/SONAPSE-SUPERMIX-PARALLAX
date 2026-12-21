"""Legal local controls. All action indices here are PICO N,S,W,E."""
from __future__ import annotations
from collections import deque
from functools import lru_cache
from importlib.util import spec_from_file_location, module_from_spec
import sys

import numpy as np

from .adapters import bits, pack
from .evidence import MOVES, NEAR, CENTER
from .io import ROOT, read, filehash
from .packet import FULL

PAIRS={a+b:("NSWE".index(a),"NSWE".index(b))
       for a in "NSWE" for b in "NSWE" if (a in "NS")!=(b in "NS")}
LOCAL=("passive",*PAIRS,"random_pair","seek","consistent","bounded","local2",
       "mapper","reactive","c548")
LARGE=("particle","sentinel","visual")
FACTORIAL=("I1","I2","D1","D2")
TIMING=("trust","wait2","compatible","preactive","reset","replay4")
NEGATIVE=("empty","constant","shuffle","wrong5","short_mask","transcript")
RULES=("axis","ignorant","benefit","agreement","task_first")
REFERENCES=("raw","clean","oracle")
STAGES={"local":LOCAL+REFERENCES, "factorial":FACTORIAL, "rules":TIMING+NEGATIVE+RULES,
        "external":LARGE}
# Static storage tie-break estimates only. Measured native footprint is reported independently.
BYTES={**{k:96 for k in LOCAL}, "mapper":550,"reactive":100,"local2":208,"c548":548,
       "consistent":108,"bounded":112,"random_pair":97,"trust":100,"wait2":100,
       "compatible":116,"reset":100,"I1":100,"I2":212,"D1":100,"D2":212,"preactive":212,
       **{k:240 for k in RULES}}
ELIGIBLE=LOCAL+FACTORIAL+("trust","wait2","compatible","preactive","reset")+RULES


@lru_cache(maxsize=None)
def optional_source(name):
    """Import the pinned MIT files, checking their complete subset before use."""
    repo={"c548":"SONAPSE-PICO-ASCENT","visual":"Pico2-Prometheus",
          "aion":"SONAPSE-SUPERMIX-AION","column":"SONAPSE-SUPERMIX-APEX"}[name]
    root=ROOT/"upstream"/repo
    for row in read(root/"subset.json"):
        if filehash(root/row["path"])!=row["sha256"]:
            raise ValueError("upstream subset changed")
    if name in ("c548","column"):
        mod,path=("ascent.filters","src/ascent/filters.py") if name=="c548" else (
                 "apex.robustness","apex/robustness.py")
        spec=spec_from_file_location(mod,root/path)
        unit=module_from_spec(spec)
        sys.modules[mod]=unit
        spec.loader.exec_module(unit)
    else:
        sys.path.insert(0,str(root/"src"))
        if name=="visual":
            from pico2 import sense as unit
        else:
            from aion.sentinel import perception as unit
    if name!="column" and not np.array_equal(unit.ACTIONS, MOVES):
        raise RuntimeError("incompatible action order")
    return unit


def filter_for(name):
    if name=="c548":
        f=optional_source(name).make_filter("asce_c548")
    elif name=="particle":
        f=optional_source("aion").ParticlePerceptionFilter()
    elif name=="sentinel":
        f=optional_source("aion").EgoConsensusV3Sentinel()
    elif name=="visual":
        f=optional_source(name).AdaptiveSenseFilter(mode="visual_odom_v2")
    else:
        return None
    f.reset()
    return f


def external_view(name,f,x):
    if name=="c548":
        return f.step(x[None])[0][0]
    if name=="visual":
        return f.filter_obs(x)
    if name=="particle":
        return f.filter(x)
    return f.filter(x)[0]


def safe_mask(ev,raw,resources):
    """Agreement across up to 16 orientations of the four unanchored components.

    Conditional on the declared healthy-or-five sensor prior. No fault-class input.
    With no translation, only known free positions can be corrected.
    """
    if ev.mask is not None:
        return ev.mask
    base=ev.bits | (raw&resources)
    if not ev.axes:
        return base
    a=int(ev.axes==2)
    shift=1 if a else 5
    # Assign zero at the start of each component except the anchored one.
    stride=5 if a else 1
    seed=ev.bits
    toggles=[]
    for i in (0,1,3,4):
        offset=i*stride
        toggle=0
        polarity=0
        for j in range(5):
            bit=offset+shift*j
            toggle |= 1<<bit
            seed |= polarity<<bit
            polarity ^= (ev.diff[a]>>bit)&1
        toggles.append(toggle)
    common=FULL
    count=0
    m=seed
    for i in range(16):
        if i:
            m ^= toggles[(i & -i).bit_length()-1]
        if m.bit_count() in (0,5) and not (m^raw)&resources:
            common &= m
            count += 1
    return common if count else base


def view(x, raw, resource, mask=0, legal=True):
    y=x.copy()
    if raw is None:
        y[:25]=np.where(y[:25]<0,.5,y[:25])
        if legal:
            y[12]=0.
            y[:25][y[25:50]>0]=0.
        return y
    word=raw^mask
    if legal:
        word &= ~(CENTER|resource)
    y[:25]=bits(word)
    return y


def local_view(name,ev,x,raw,res,filt=None):
    if filt is not None:
        return external_view(name,filt,x.copy())
    if name in ("raw","clean"):
        return view(x,raw,res,0,False)
    if raw is None:
        return view(x,None,res)
    if name in ("consistent","bounded","mapper","local2"):
        mask=safe_mask(ev,raw,res)
    elif name=="seek":
        mask=ev.bits
    else:
        mask=ev.mask or 0
    return view(x,raw,res,mask)


def schedule(name,t,ev,x,base,logits,random_pair,budget):
    if budget<=0 or t>=8:
        return base,False
    if t<2 and (name in PAIRS or name=="random_pair"):
        return (PAIRS.get(name) or random_pair)[t],True
    if name in ("seek","bounded") and ev.mask is None and not ev.invalid:
        # Prefer task motion when it already exposes the missing axis.
        axis=ev.axes
        if axis==0:
            return max(range(4),key=lambda a:(x[NEAR[a]]<.5,logits[a])),True
        opts=(2,3) if axis==1 else (0,1)
        if all(x[NEAR[a]]>.5 for a in opts):
            return base,False
        return max(opts,key=lambda a:(x[NEAR[a]]<.5,logits[a])),True
    return base,False


class Mapper:
    """A 15×15 sliding observation map. Breadth-first search to a resource or frontier."""
    def __init__(self,reactive=False):
        self.reactive=reactive
        self.cells={}
        self.pos=(0,0)

    def act(self,x,ev,cmd,t):
        if self.reactive:
            self.cells.clear()
        if ev.moved and cmd is not None:
            dy,dx=MOVES[cmd]
            self.pos=(self.pos[0]+dy,self.pos[1]+dx)
        y,x0=self.pos
        if not self.reactive:
            self.cells={k:v for k,v in self.cells.items()
                        if abs(k[0]-y)<=7 and abs(k[1]-x0)<=7}
        for i in range(25):
            p=(y+i//5-2,x0+i%5-2)
            self.cells[p]=3 if x[i+25]>.5 else (1 if x[i]>.5 else 2)
        seen={self.pos}
        q=deque([(self.pos,-1,0)])
        option=None
        best=1<<20
        while q:
            (r,c),first,d=q.popleft()
            if self.cells[(r,c)]==3:
                return first
            for a,(dr,dc) in enumerate(MOVES):
                nxt=(r+dr,c+dc)
                if nxt in seen:
                    continue
                seen.add(nxt)
                value=self.cells.get(nxt,0)
                if not value:
                    if first>=0 and (d<best):
                        option,best=first,d
                elif value!=1:
                    q.append((nxt,first if first>=0 else a,d+1))
        if option is not None:
            return option
        return (t//2)%4
