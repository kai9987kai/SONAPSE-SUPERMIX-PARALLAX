"""Exploratory reverse transfer. No simulator, split, mask or cost labels enter these APIs."""
from __future__ import annotations
import numpy as np
from .adapters import (core,observation,bits,pack,APEX_TO_PICO,PICO_TO_APEX,Sensor,Visits,
                       new_courier,rank)
from .controls import optional_source,safe_mask
from .evidence import Evidence
from .packet import encode,parse
from .selector import options,choose

ARMS=("raw","local","column","trust","immediate","delayed","axis","benefit","true_mask")


class PicoSender:
    """The 55-float observation contains a previous command, never an executed move."""
    def __init__(self):
        self.policy=core()
        self.ev=Evidence(ttl=64)
        self.t=self.overrides=self.probes=0
        self.previous=None
        self.disconnected=False
        self.found=-1

    def step(self,serialized):
        if self.disconnected or self.t>=60:
            raise ValueError("inactive deployment")
        x=observation(serialized)
        a=int(x[50:54].argmax()) if x[50:54].any() else None
        if a!=self.previous or min(x[:25])<0:
            raise ValueError("incorrect or incomplete prefix")
        raw=pack(x[:25].astype(np.int8))
        self.ev.update(raw,a,resources=pack(x[25:50].astype(np.int8)))
        y=x.copy()
        if self.ev.mask is not None:
            if self.found<0:
                self.found=self.t
            y[:25]=bits(raw^self.ev.mask)
        task=int(self.policy.step(y)[0])
        cmd=(3,1)[self.t] if self.t<2 else task
        self.probes+=int(self.t<2)
        self.overrides+=int(cmd!=task)
        self.previous=cmd
        self.t+=1
        return cmd

    def finish(self):
        if self.disconnected:
            raise ValueError("second message")
        self.disconnected=True
        return encode(self.ev.mask)


def command(policy,x):
    _,logits,_=policy.predict(x[0])
    return int(rank(logits[None],x)[0].argmax())


class ApexReceiver:
    """One shared visit history, updated once with factual odometry. Frozen APEX ranks."""
    def __init__(self,method,packet):
        if method not in ARMS:
            raise ValueError(method)
        self.method=method
        self.hint,self.status=parse(packet)
        if method in ("raw","local","column"):
            self.hint=None
        self.ev=Evidence(ttl=128)
        self.history=Visits(1,"raw")
        self.local=new_courier()
        self.dual=method in ("axis","benefit")
        self.other=new_courier() if self.dual else None
        self.column=optional_source("column").ColumnCalibration(1) if method=="column" else None
        self.t=self.used=self.probes=self.overrides=self.calls=self.probe_ticks=0
        self.previous=None
        self.first=self.reject=self.found=-1

    def step(self,walls,beacon,motion):
        if (len(walls)!=25 or len(beacon)!=16 or len(motion)!=4 or max(walls)>1
                or sum(motion)>1):
            raise ValueError("invalid APEX input")
        moved=motion.index(1) if 1 in motion else None
        if moved is not None and moved!=self.previous:
            raise ValueError("non-factual motion")
        raw=pack(np.frombuffer(walls,np.int8))
        pending=self.hint if self.reject<0 else None
        e=self.ev
        e.update(raw,None if moved is None else APEX_TO_PICO[moved],pending,executed=True)
        if e.mask is not None and self.found<0:
            self.found=self.t
        if self.method not in ("trust","true_mask") and pending is not None and (
           e.mismatch or (e.mask is not None and pending!=e.mask)):
            self.reject=self.t
        active=pending is not None and self.reject<0
        if self.method=="delayed":
            active=active and bool(e.axes)
        if self.dual and e.mask is not None:
            active=False
        if active and self.first<0:
            self.first=self.t
        self.used+=int(active)
        s=Sensor(np.frombuffer(walls,np.int8)[None],np.frombuffer(beacon,"<f4")[None],
                 np.frombuffer(motion,np.int8)[None])
        if self.column is not None:
            s=self.column.correct(s)
        # Motion, beacon and visit counts are shared, never recomputed for a second branch.
        local=self.history.encode(s)
        if self.method not in ("column","raw"):
            local[0,:25]=bits(raw^safe_mask(e,raw,0))
        if active:
            donor=local.copy()
            donor[0,:25]=bits(raw^pending)
        test=False
        if active and self.dual:
            if self.first==self.t:
                self.other.h[:]=self.local.h
            la=APEX_TO_PICO[command(self.local,local)]
            da=APEX_TO_PICO[command(self.other,donor)]
            # Beacon bearings are not an occupied-cell label. No resource bit is inferred.
            lv=np.zeros(55,np.float32)
            dv=lv.copy()
            lv[:25]=local[0,:25]
            dv[:25]=donor[0,:25]
            choices=options(la,da,lv,dv,e,pending)
            action,test,_=choose(self.method,choices,la,da,e,2-self.probes,self.t)
            if not test and action not in (la,da):
                raise ValueError("non-task command")
            self.overrides+=int(action!=da)
            a=PICO_TO_APEX[action]
            self.calls+=2
        else:
            a=command(self.local,donor if active else local)
            self.calls+=1
        if test:
            self.probes+=1
            self.probe_ticks|=1<<self.t
        self.t+=1
        self.previous=a
        return a,test
