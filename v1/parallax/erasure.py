"""Exploratory ablation of the movement planner's interpretation of missing cells.

None of these controllers participates in the six locked tests.
"""
from __future__ import annotations
import argparse
from collections import Counter, deque
import gzip
import time
import numpy as np

from .audit import physics
from .controls import MOVES, Mapper
from .followup import prerequisites
from .io import (ROOT, RUNS, REPORTS, canonical, read, digest, filehash, atomic, dump, mark,
                 space, timestamp, environment)
from .jobs import verified
from .paired import controller
from .partition import records
from .protocol import verify_lock
from .runner import Guard, NAMES, treatment
from .worlds import Timeline, load_target

PLAN=ROOT/"supplement/erasure-plan.json"


class Frontier(Mapper):
    """Same search and ties as the frozen mapper. A neutral patch value is unknown."""
    def act(self,x,ev,cmd,t):
        if ev.moved and cmd is not None:
            dy,dx=MOVES[cmd]
            self.pos=(self.pos[0]+dy,self.pos[1]+dx)
        y,x0=self.pos
        self.cells={k:v for k,v in self.cells.items() if abs(k[0]-y)<=7 and abs(k[1]-x0)<=7}
        for i in range(25):
            p=(y+i//5-2,x0+i%5-2)
            if x[i+25]>.5:
                value=3
            elif i==12:
                value=2
            else:
                value={1.:1,0.:2,.5:0}[float(x[i])]
            self.cells[p]=value
        reached={self.pos}
        queue=deque([(self.pos,-1)])
        option=None
        while queue:
            pos,command=queue.popleft()
            if self.cells[pos]==3:
                return command
            for a,(dy,dx) in enumerate(MOVES):
                point=pos[0]+dy,pos[1]+dx
                if point in reached:
                    continue
                reached.add(point)
                value=self.cells.get(point,0)
                if value==0:
                    if option is None and command>=0:
                        option=command
                elif value!=1:
                    queue.append((point,command if command>=0 else a))
        # The same fallback action may enter the unknown. It creates no free-cell evidence.
        return (t//2)%4 if option is None else option


def simulate(tl,d,method,frontier):
    receiver=controller(method,"mapper")
    packet,size=treatment(method,tl.g,tl.regime,d)
    receiver.reset(packet)
    if frontier:
        if method=="mapper":
            receiver.mapper=Frontier()
        else:
            receiver.shadow=Frontier()
    w=tl.reset()
    previous=None
    path=[]
    guard=Guard()
    n=Counter()
    while not w.done:
        obs,previous=tl.view(w,previous)
        previous_calls=receiver.calls
        a=receiver.step(obs)
        guard.step(w.t,a,receiver.log,receiver.calls-previous_calls)
        path.append(NAMES[a])
        x=np.frombuffer(obs,"<f4")
        erased=bool((x[:25]<0).any())
        ev=receiver.evidence
        if erased:
            if not ev.invalid or ev.known or ev.axes or ev.prev is not None or ev.mask is not None:
                raise ValueError("unknown sensor values entered the binary solver")
            if receiver.log["active"]:
                raise ValueError("advice remained active on incomplete evidence")
        exit_index=(7,17,11,13)[a]
        unknown=bool(x[exit_index]<0 and not x[25+exit_index])
        pos=w.pos
        w.step(a)
        hit=w.pos==pos
        n.update(incomplete=int(erased),unknown_moves=int(unknown),
                 blocked_unknown=int(unknown and hit),hits=int(hit),
                 blocked_probes=int(hit and receiver.log["probe"]))
    r=dict(g=tl.g["id"],m=method,planner="frontier" if frontier else "frozen",r=tl.regime,
           win=int(w.success),pickups=w.collected,path="".join(path),steps=w.t,
           probes=guard.probes,probe_ticks=guard.mask,calls=guard.calls,bytes=size,**n)
    physics(tl.base,tl.g,r)
    if guard.calls!=receiver.calls or guard.probes!=receiver.probes:
        raise ValueError("debit drift")
    return r


def run(profile):
    start=time.monotonic()
    begin=timestamp()
    if profile!="development":
        prerequisites()
    lock=verify_lock()["digest"]
    space(True)
    methods=("mapper","benefit")
    groups=[g for g in records(profile) if g["family"]=="ordinary" and g["stress"]]
    ids={g["id"] for g in groups}
    donors=read(RUNS/profile/"donors.json")
    stages=("local","choices") if profile=="development" else ("locked",)
    ref={(x["g"],x["m"],x["r"]):x for k in stages for x in verified(RUNS/profile/k)
        if x["g"] in ids and x["m"] in methods and x["r"] in ("persistent","missing")}
    if len(ref)!=4*len(groups):
        raise ValueError("missing reference")
    rows=[]
    totals={k:Counter() for k in ("mapper","benefit","frontier_mapper","frontier_benefit")}
    contrasts={k:Counter() for k in ("mapper","benefit","frontier_pair")}
    for g in groups:
        if len(rows)%128==0:
            space()
        i=g["id"]
        base=load_target(g)
        missing=Timeline(g,"missing",base)
        persistent=Timeline(g,"persistent",base)
        pairs={}
        for method in methods:
            old=simulate(missing,donors[i],method,False)
            new=simulate(missing,donors[i],method,True)
            ctrl=simulate(persistent,donors[i],method,True)
            for r in (old,ctrl):
                reference=ref[i,method,r["r"]]
                if any(r[k]!=reference[k] for k in r.keys()&reference.keys()):
                    raise ValueError(f"input replay drift {i} {method} {r['r']}")
            pairs[method]=(new,old)
            rows.extend((old,new))
            for p,r in [(method,old),("frontier_"+method,new)]:
                totals[p].update({k:r[k] for k in ("win","hits","steps","calls","probes",
                                 "incomplete","unknown_moves","blocked_unknown")})
        pairs["frontier_pair"]=(pairs["benefit"][0],pairs["mapper"][0])
        for k,(a,b) in pairs.items():
            gap=a["win"]-b["win"]
            contrasts[k].update(wins=int(gap>0),losses=int(gap<0),ties=int(not gap),
                               paths_changed=int(a["path"]!=b["path"]))
    for values in contrasts.values():
        values["delta_pp"]=100*(values["wins"]-values["losses"])/len(groups)
    payload=gzip.compress(b"".join(canonical(r)+b"\n" for r in rows),mtime=0)
    dst=RUNS/"erasure"/profile
    path=dst/"rows.jsonl.gz"
    out=REPORTS/f"erasure-{profile}.json"
    result=dict(schema="parallax/erasure-v1",profile=profile,digest=lock,environment=environment(),
        source=filehash(__file__),plan=filehash(PLAN),groups=len(groups),conditions="missing",
        rows=len(rows),payload=digest(payload),matched_persistent_control_paths=2*len(groups),
        verified_frozen_paths=2*len(groups),contrasts=contrasts,totals=totals,
        group_inputs=filehash(RUNS/profile/"groups.json"),donors=filehash(RUNS/profile/"donors.json"),
        start=begin,end=timestamp(),wall_s=time.monotonic()-start,
        scope="Shared sample. Movement sensitivity only. No new primary tests, fitting or pooling.")
    if out.exists():
        existing=read(out)
        for k in ("start","end","wall_s"):
            result[k]=existing[k]
        if existing!=result or filehash(path)!=digest(payload):
            raise ValueError("erasure receipt drift")
    else:
        atomic(path,payload)
        dump(out,result)
    mark("python -m parallax.erasure --profile "+profile,start,[path,out],
         "python tools/provenance.py","Supplementary missing-cell diagnostic only.")
    print(profile,len(groups),contrasts,flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--profile",choices=("development","confirm","replication"),required=True)
    run(cli.parse_args().profile)
