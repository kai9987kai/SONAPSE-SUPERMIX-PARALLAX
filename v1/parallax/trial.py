"""Observation replay harness, with separate accounting and optional held-out traces."""
from __future__ import annotations
import numpy as np
from .paired import controller
from .runner import Guard, treatment, CHECKPOINT, NAMES


def trial(tl,d,method,fallback="mapper",models=None,trace=False,packet=None):
    msg,nbytes=treatment(method,tl.g,tl.regime,d)
    if packet is not None:
        msg,nbytes=packet,len(packet)
    w=tl.reset()
    p=controller(method,fallback,models)
    p.reset(msg)
    guard=Guard(method=="replay4")
    path=[]
    first=dict(first=-1,reject=-1,found=-1,disagrees=-1,branch_diff=-1)
    count=dict(hits=0,blocked_probes=0,used=0,agree=0,agree_blocked=0,
               first_calls=0,second_calls=0,recomputed=0,checks=0,
               local_forwards=0,advice_forwards=0,door_visible=0)
    prev=None
    legal,audit=[],[]
    while not w.done:
        t=w.t
        if method=="oracle" and tl.regime=="mid_swap" and t==8:
            p.hint=tl.g["other"]
            nbytes+=4
        obs,prev=tl.view(w,prev,clean=method=="clean")
        before=p.calls
        h2_before=p.second.forwards if hasattr(p,"second") else 0
        cmd=p.step(obs)
        info=p.log
        delta=p.calls-before
        guard.step(t,cmd,info,delta)
        second=(p.second.forwards-h2_before if hasattr(p,"second") else 0)
        donor_call=second or int(info["active"] and delta>0)
        count["advice_forwards"]+=donor_call
        count["local_forwards"]+=delta-donor_call
        count["first_calls"]+=int(delta>=1)
        count["second_calls"]+=int(delta>=2)
        count["recomputed"]+=max(0,delta-2)
        count["used"]+=int(info["active"])
        count["checks"]+=int(info["choices"] is not None)
        pair=(info["active"] and info["local"] is not None and info["donor"] is not None)
        agree=pair and info["local"]==info["donor"]
        count["agree"]+=int(agree)
        for key,flag in (("first",info["active"]),("reject",info["reject"]),
                         ("found",info["mask"] is not None),("disagrees",info["disagree"]),
                         ("branch_diff",pair and not agree)):
            if flag and first[key]<0:
                first[key]=t
        path.append(NAMES[cmd])
        pos=w.pos
        door_visible=(tl.door is not None and t==tl.door[0] and
                      max(abs(pos[i]-tl.door[i+1]) for i in (0,1))<=2)
        count["door_visible"]+=int(door_visible)
        w.step(cmd)
        blocked=w.pos==pos
        count["hits"]+=int(blocked)
        count["blocked_probes"]+=int(blocked and info["probe"])
        count["agree_blocked"]+=int(agree and blocked)
        if trace:
            def scores(state):
                return None if state is None or state.logits is None else state.logits[0].tolist()
            legal.append({**info,"obs":obs.hex(),"calls":delta,"status":p.status,
                          "features":p.feat,"pickup":int(np.frombuffer(obs,"<f4")[54]),
                          "local_scores":scores(getattr(p,"first",None)),
                          "donor_scores":scores(getattr(p,"second",None)) if second else None})
            audit.append(dict(pos=list(map(int,pos)),next=list(map(int,w.pos)),blocked=blocked,
                     picked=int(w.got),collected=w.collected,door_visible=bool(door_visible)))
    if guard.calls!=p.calls or guard.probes!=p.probes:
        raise ValueError("meter mismatch")
    row=dict(g=tl.g["id"],r=tl.regime,m=method,checkpoint=CHECKPOINT,win=int(w.success),steps=w.t,
          D=d["win"],pickups=w.collected,probes=guard.probes,probe_ticks=guard.mask,
          overrides=guard.overrides,passive=w.t-guard.probes,peak_calls=guard.peak,calls=guard.calls,
          packet=msg.hex(),bytes=nbytes,parse=p.status,conflicts=p.evidence.conflicts,
          path="".join(path),**first,**count)
    return (row,legal,audit) if trace else row
