"""Frozen policy state machine. This module does not import a simulator or run ledger."""
from collections import deque
from zlib import crc32
import numpy as np

from .adapters import core, observation, pack
from .controls import (LOCAL, LARGE, RULES, NEGATIVE, PAIRS, REFERENCES, Mapper,
                      filter_for, local_view, view, schedule)
from .evidence import Evidence, NEAR
from .packet import ABSENT, parse
from .selector import options, choose, features

DUAL=("I2","D2","preactive",*RULES)
LEARNED=("tree","linear","mlp","shuffled","prior")
DELAYED=("D1","D2","preactive","compatible","wait2")


class Receiver:
    """Public calls are reset(bytes) and step(obs55). Every episode starts with zero states."""
    def __init__(self,method,fallback="ES",model=None):
        self.name=method
        self.mode="axis" if method in NEGATIVE else method
        self.fallback=method if method in (*LOCAL,*LARGE,"clean","raw") else fallback
        self.model=model
        self.ready=False

    def reset(self,packet=ABSENT):
        self.hint,self.status=parse(packet)
        if self.mode in (*LOCAL,*LARGE,"clean","raw"):
            self.hint=None
        self.evidence=Evidence()
        self.first=core()
        self.second=core()
        self.aux=core() if self.fallback=="local2" else None
        self.filter=filter_for(self.fallback)
        self.mapper=(Mapper(self.fallback=="reactive")
                     if self.fallback in ("mapper","reactive") else None)
        self.t=self.repeats=self.probes=0
        self.used=self.revoked=self.checked=False
        self.last=None
        self.random_pair=None
        self.buffer=deque(maxlen=4)
        self.log=None
        self.choices=None
        self.feat=None
        self.ready=True

    @property
    def calls(self):
        return self.first.forwards+self.second.forwards+(self.aux.forwards if self.aux else 0)

    def step(self,obs55):
        if not self.ready or self.t>=60:
            raise RuntimeError("reset required")
        x=observation(obs55)
        prev=int(x[50:54].argmax()) if x[50:54].any() else None
        if prev!=self.last:
            raise ValueError("non-factual command history")
        t=self.t
        ev=self.evidence
        raw=pack(x[:25].astype(np.int8)) if x[:25].min()>=0 else None
        res=pack(x[25:50].astype(np.int8))
        name=self.mode
        pending=None if self.revoked else self.hint
        ev.update(raw,prev,pending,res)
        self.checked |= ev.moved
        disagree=ev.mask is not None and pending is not None and ev.mask!=pending
        reject=(pending is not None and name not in ("trust","oracle") and
                (ev.mismatch or disagree or ev.invalid or
                 (name=="compatible" and pending.bit_count() not in (0,5))))
        # Revocation has priority over first acceptance, including at tick zero.
        if reject:
            self.revoked=True
        usable=pending is not None and not self.revoked
        active=usable and (name not in DELAYED or (ev.axes==3 if name=="wait2" else self.checked))
        dual=name in DUAL or name in LEARNED
        control=name in RULES or name in LEARNED
        if control and ev.mask is not None:
            active=False
        if self.fallback=="random_pair" and t==0:
            self.random_pair=tuple(PAIRS.values())[crc32(x.tobytes())%8]
        lv=local_view(self.fallback,ev,x,raw,res,self.filter)
        dv=view(x,raw,res,pending or 0,False) if usable else None
        map_action=self.mapper.act(lv,ev,prev,t) if self.mapper else None
        self.choices=self.feat=None
        la=da=base=None
        probe=False
        if reject and self.used:
            if name in ("reset","replay4"):
                self.first.reset()
                if name=="replay4":
                    for older in self.buffer:
                        self.first.step(older)
        if name=="replay4":
            self.buffer.append(lv.copy())
        if active and dual and not self.used and name!="preactive":
            self.second.h[:]=self.first.h
        if active and not dual:
            da=int(self.first.step(dv)[0])
        else:
            if map_action is None or self.name not in ("mapper","reactive"):
                la=int(self.first.step(lv)[0])
            if map_action is not None:
                la=map_action
            if active or (name=="preactive" and usable):
                da=int(self.second.step(dv)[0])
            elif self.aux is not None:
                alt=int(self.aux.step(view(x,raw,res,ev.bits))[0])
                if lv[NEAR[la]]>.5 and lv[NEAR[alt]]<.5:
                    la=alt
        if active:
            self.used=True
            base=da
            if control:
                self.choices=options(la,da,lv,dv,ev,pending)
                if t<8 and self.probes<2 and la!=da:
                    self.feat=[features(c,t,2-self.probes,ev,self.repeats,la,da,lv,
                                 self.first.logits[0],self.second.logits[0]) for c in self.choices]
                if name in LEARNED and self.feat is not None:
                    if self.model is None:
                        raise ValueError("missing frozen selector")
                    from .learning import predict_action
                    action,probe,why=predict_action(self.model,self.feat,la,da)
                else:
                    action,probe,why=choose("axis" if name in LEARNED else name,self.choices,
                                           la,da,ev,2-self.probes,t)
            else:
                action,why=da,"hint"
        else:
            base=la
            logits=self.first.logits[0] if self.first.logits is not None else (0.,)*4
            action,probe=schedule(self.fallback,t,ev,lv,la,logits,self.random_pair,2-self.probes)
            why=("fallback probe" if probe else "revoked" if reject else
                 "local solution" if ev.mask is not None else "waiting" if usable else "local")
        self.probes+=int(probe)
        self.log=dict(t=t,cmd=action,local=la,donor=da,base=base,probe=probe,why=why,
             active=active,reject=reject,revoked=self.revoked,checked=self.checked,
             known=ev.known,mask=ev.mask,disagree=disagree,axes=ev.axes,
             remaining=2-self.probes,conflicts=ev.conflicts,diagnosis=ev.reason,
             translated=ev.translated,stationary=ev.stationary,resource_bad=ev.resource_bad,
             repeats=self.repeats,raw=raw,resources=res,choices=self.choices)
        self.repeats=self.repeats+1 if self.last==action else 1
        self.last=action
        self.t+=1
        return action
