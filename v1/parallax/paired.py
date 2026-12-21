"""The GRU comparison after the mapper won validation.

The original development screen routes every reversion to the mapper. This explicit
variant isolates recurrent state after an accepted packet. It leaves immediate
rejection and all no-packet trajectories with the selected local policy.
"""
from __future__ import annotations
import numpy as np
from .memory import Receiver, LEARNED
from .adapters import observation, pack
from .controls import (LOCAL, REFERENCES, LARGE, FACTORIAL, TIMING, RULES, NEGATIVE, Mapper,
                       local_view, view)
from .evidence import Evidence, CENTER
from .packet import parse
from .selector import options

MAP_CONTROLS=("map_hint","map_check")
REVERSION=FACTORIAL+TIMING


class Paired(Receiver):
    """Both task proposals come from Core28 when the packet is unresolved."""
    def reset(self,packet):
        super().reset(packet)
        # The shadow follows the actual trajectory and never sees the hint.
        self.shadow=self.mapper
        self.mapper=None

    def step(self,obs55):
        old=self.last
        used_before=self.used
        repeats=self.repeats
        action=super().step(obs55)
        info=self.log
        info["local_gru"]=info["local"]
        if self.shadow is None:
            return action
        x=np.frombuffer(obs55,"<f4") if isinstance(obs55,bytes) else np.asarray(obs55,np.float32)
        lv=local_view(self.fallback,self.evidence,x,info["raw"],info["resources"])
        fallback_cmd=self.shadow.act(lv,self.evidence,old,self.t-1)
        info["fallback"]=fallback_cmd
        # A previously activated factorial arm resumes the local-input GRU,
        # retaining its mixed state (single) or its factual local state (dual).
        recover_gru=self.mode in REVERSION and used_before and self.revoked
        if not info["active"] and not recover_gru:
            info.update(cmd=fallback_cmd,base=fallback_cmd,local=fallback_cmd)
            self.last=action=fallback_cmd
            self.repeats=repeats+1 if old==action else 1
        if recover_gru:
            info["why"]="resume local GRU" if self.mode in ("D2","I2","preactive") else "switch input"
        return action


class MapAdvice:
    """A second competitive control. Apply evidence to a single sliding map, no GRU."""
    def __init__(self,name):
        self.name=name

    def reset(self,packet):
        self.hint,self.status=parse(packet)
        self.t=self.probes=self.calls=self.repeats=0
        self.last=None
        self.evidence=Evidence()
        self.mapper=Mapper()
        self.revoked=self.checked=self.used=False
        self.feat=None

    def step(self,obs55):
        x=observation(obs55)
        prev=int(x[50:54].argmax()) if x[50:54].any() else None
        if self.t>=60 or prev!=self.last:
            raise ValueError("factual prefix required")
        raw=pack(x[:25].astype(np.int8)) if x[:25].min()>=0 else None
        res=pack(x[25:50].astype(np.int8))
        ev=self.evidence
        hint=None if self.revoked else self.hint
        ev.update(raw,prev,hint,res)
        self.checked|=ev.moved
        disagree=ev.mask is not None and hint is not None and ev.mask!=hint
        reject=hint is not None and (ev.mismatch or ev.invalid or disagree)
        self.revoked|=reject
        active=(hint is not None and not self.revoked and ev.mask is None and
                (self.name=="map_hint" or self.checked))
        self.used|=active
        current=view(x,raw,res,hint) if active else local_view("mapper",ev,x,raw,res)
        a=self.mapper.act(current,ev,prev,self.t)
        self.log=dict(t=self.t,cmd=a,base=a,local=None if active else a,donor=a if active else None,
             probe=False,active=active,reject=reject,revoked=self.revoked,checked=self.checked,
             known=ev.known,mask=ev.mask,disagree=disagree,axes=ev.axes,
             remaining=2,conflicts=ev.conflicts,diagnosis=ev.reason,translated=ev.translated,
             stationary=ev.stationary,resource_bad=ev.resource_bad,repeats=self.repeats,
             raw=raw,resources=res,choices=None,why="map with hint" if active else "local map")
        self.repeats=self.repeats+1 if a==prev else 1
        self.last=a
        self.t+=1
        return a


def controller(name,fallback,models=None):
    if name in MAP_CONTROLS:
        return MapAdvice(name)
    if name.startswith("mapped_"):
        return Receiver(name[7:],fallback)
    if name in (*LOCAL,*REFERENCES,*LARGE):
        return Receiver(name,fallback)
    if name not in (*FACTORIAL,*TIMING,*NEGATIVE,*RULES,*LEARNED):
        raise ValueError("unknown controller "+name)
    return Paired(name,fallback,(models or {}).get(name))
