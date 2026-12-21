"""Read-only outcome verification using a second simulator and the committed controller.

Compute positions, sensor bytes, fault schedule, source bearing and costs independently.
Every replayed action must match the original row as soon as the controller returns it.
No replacement trials, tuning, selection, or scoring.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (ROOT, RUNS, REPORTS, CORE, canonical, digest, filehash, read, dump,
                         mark, timestamp, environment, space)
import numpy as np
from parallax.adapters import Courier
from parallax.paired import controller
from parallax.learning import decode_artifact
from parallax.partition import records
from parallax.protocol import recipe, verify_lock
from parallax.traces import source
from parallax.jobs import commit,valid,unpack
from parallax.worlds import generate,load_target

DIRECTIONS={"N":(-1,0),"S":(1,0),"E":(0,1),"W":(0,-1)}
OFFSETS=tuple((a,b) for a in range(-2,3) for b in range(-2,3))
ZERO=bytes(4)
EMPTY=(0,)*25
PICO="NSWE"
APEX="NESW"


def insist(statement,issue):
    if not statement:
        raise ValueError(issue)


def encode_mask(mask):
    return ZERO if mask is None else struct.pack("<I",(1<<25)|mask)


def courier(g,original):
    layout=generate(g["source"])
    insist(layout.family=="rect","source boundary")
    h,w=len(layout.rows),len(layout.rows[0])
    x,y=layout.points[0]
    motion=bytes(4)
    agent=Courier()
    seen,returned=False,False
    hits=0
    found=-1
    transcript=(1<<75)|(2<<77)
    short=ZERO
    commands=[]
    # APEX wraps the sensor grid and clips physical movement at the perimeter wall.
    for t in range(2*(h+w)):
        mask=g["mask"]
        raw=bytes((layout.rows[(x+u)%h][(y+v)%w]!=".")^((mask>>i)&1)
                  for i,(u,v) in enumerate(OFFSETS))
        q,r=layout.points[0 if seen else 1]
        delta=q-x,r-y
        bear=[max(0,delta[0]*u+delta[1]*v) for u,v in map(DIRECTIONS.get,APEX)]
        beacon=struct.pack("<4f",*(a/max(1,sum(bear)) for a in bear))
        a=agent.step(raw,beacon,motion)
        insist(t<len(original["path"]) and APEX[a]==original["path"][t],f"source command {t}")
        if found<0 and agent.encoder.cal.mask is not None:
            found=t
        if t<3:
            transcript|=sum(int(bit)<<j for j,bit in enumerate(raw))<<(t*25)
            if t:
                transcript|=int(any(motion))<<(78+t)
        if t==2:
            short=encode_mask(agent.encoder.cal.mask)
        commands.append(APEX[a])
        u,v=DIRECTIONS[APEX[a]]
        hit=layout.rows[x+u][y+v]!="."
        hits+=hit
        if not hit:
            x,y=x+u,y+v
        motion=bytes(int(not hit and j==a) for j in range(4))
        seen|=(x,y)==layout.points[1]
        returned=seen and (x,y)==layout.points[0]
        if returned:
            break
    result=dict(g=g["id"],win=int(returned),steps=len(commands),path="".join(commands),
                hits=hits,found=found,probes=2,overrides=agent.overrides,
                packet=agent.encoder.finish().hex(),short=short.hex(),
                bars=transcript.to_bytes(11,"little").hex())
    insist(result==original,"source fields "+str([k for k in result if result[k]!=original[k]]))
    return result


def cases(g):
    if g["family"]=="healthy":
        return ("healthy",)
    if g["family"] in ("row","column"):
        return ("structured",)
    more=("delay","missing","flicker","false_wall","mid_swap") if g["stress"] else ()
    return ("persistent","random","scene","stale_healthy",*more)


class Inputs:
    """Independent sensor and movement equations. No GridWorld.step, obs, or Timeline."""
    def __init__(self,g,w,regime):
        self.source=g
        self.r=regime
        self.h,self.w=map(int,w.walls.shape)
        self.origin=tuple(map(int,w.start))
        self.locations=frozenset(tuple(map(int,a)) for a in w.res0)
        self.rocks=frozenset((int(x),int(y)) for x,y in zip(*np.nonzero(w.walls)))
        self.door=tuple(g["door"]) if regime=="scene" else None
        self.first=(0 if regime in ("healthy","stale_healthy") else
                    g["other"] if regime in ("random","structured") else g["mask"])
        self.noise=None
        self.walls={}
        self.food={}
        if regime in ("missing","false_wall","flicker"):
            key=int(hashlib.sha256(json.dumps([int(g["event"]),regime,0],
                           separators=(",",":")).encode()).hexdigest()[:16],16)
            noise=np.random.default_rng(key).random((60,25))
            p={"missing":.1,"flicker":.05,"false_wall":.08}[regime]
            self.noise=[tuple(np.flatnonzero(row<p).tolist()) for row in noise]

    def blocked(self,pos,t):
        return pos in self.rocks and not (
            self.door and t>=self.door[0] and pos==self.door[1:])

    def frame(self,pos,items,t,cmd,got,prev,clean):
        x,y=pos
        mask=0 if clean else self.source["other"] if self.r=="mid_swap" and t>=8 else self.first
        wk=pos,mask,bool(self.door and t>=self.door[0])
        if wk not in self.walls:
            values=[]
            for i,(u,v) in enumerate(OFFSETS):
                a,b=x+u,y+v
                rock=not (0<=a<self.h and 0<=b<self.w) or self.blocked((a,b),t)
                values.append(int(rock)^((mask>>i)&1))
            self.walls[wk]=tuple(values)
        now=self.walls[wk]
        visible=prev if self.r=="delay" and not clean and t else now
        if self.noise is not None and not clean:
            visible=list(visible)
            for i in self.noise[t]:
                visible[i]=-1 if self.r=="missing" else 1 if self.r=="false_wall" else 1-visible[i]
        fk=pos,items
        if fk not in self.food:
            self.food[fk]=tuple(int((x+u,y+v) in items) for u,v in OFFSETS)
        last=(0,0,0,0) if cmd is None else tuple(int(cmd==a) for a in range(4))
        return struct.pack("<55f",*visible,*self.food[fk],*last,got),now


def first_delta(x,y,begin=0):
    if begin<0:
        return -1
    return next((t for t in range(begin,min(len(x),len(y))) if x[t]!=y[t]),-1)


def receiver(env,d,m,models,original):
    g,r=env.source,env.r
    if m in ("mapper","consistent","clean","raw","empty"):
        msg=ZERO
        cost=4 if m=="empty" else 0
    elif m=="oracle":
        msg=encode_mask(env.first)
        cost=4
    else:
        msg=bytes.fromhex(d["packet"])
        cost=4
    policy=controller(m,"mapper",models)
    policy.reset(msg)
    pos,items=env.origin,env.locations
    prev=last=None
    events=dict(first=-1,found=-1,reject=-1,branch_diff=-1,disagrees=-1)
    got=mask=hits=blocked=overrides=peak=used=checks=common=joint_hit=visible=0
    one=two=calls=advice=0
    actions=[]
    for t in range(60):
        if m=="oracle" and t==8 and r=="mid_swap":
            policy.hint=g["other"]
            cost+=4
        data,prev=env.frame(pos,items,t,last,got,prev,m=="clean")
        n0=policy.calls
        a=policy.step(data)
        if t>=len(original["path"]) or PICO[a]!=original["path"][t]:
            raise ValueError(f"group {g['id']} {r} {m} tick {t}, command {a}, input {data.hex()}")
        actions.append(PICO[a])
        z=policy.log
        n=policy.calls-n0
        insist(0<=n<=2 and z["cmd"]==a,"decision cost or logging")
        calls+=n
        peak=max(peak,n)
        one+=int(n>=1)
        two+=int(n==2)
        advice+=int(z["active"] and n>0)
        probe=bool(z["probe"])
        if probe:
            insist(mask.bit_count()<2 and t<8,"diagnostic allowance")
            mask|=1<<t
        else:
            insist(a==z["local"] or (z["active"] and a==z["donor"]),"undeclared movement")
        used+=int(z["active"])
        overrides+=int(a!=z["base"])
        checks+=int(z["choices"] is not None)
        both=z["active"] and z["local"] is not None and z["donor"] is not None
        equal=bool(both and z["local"]==z["donor"])
        common+=int(equal)
        for key,flag in (("first",z["active"]),("found",z["mask"] is not None),
                  ("reject",z["reject"]),("disagrees",z["disagree"]),("branch_diff",both and not equal)):
            if flag and events[key]<0:
                events[key]=t
        if env.door and t==env.door[0]:
            visible=int(max(abs(pos[j]-env.door[j+1]) for j in range(2))<=2)
        dy,dx=DIRECTIONS[PICO[a]]
        dest=pos[0]+dy,pos[1]+dx
        hit=env.blocked(dest,t)
        if hit:
            hits+=1
            blocked+=int(probe)
            joint_hit+=int(equal)
        else:
            pos=dest
        last=a
        got=int(pos in items)
        if got:
            items=items-{pos}
        if not items:
            break
    steps=len(actions)
    return dict(g=g["id"],r=r,m=m,checkpoint=CORE[:16],win=int(not items),steps=steps,
        D=d["win"],pickups=5-len(items),probes=mask.bit_count(),probe_ticks=mask,
        overrides=overrides,passive=steps-mask.bit_count(),peak_calls=peak,calls=calls,
        packet=msg.hex(),bytes=cost,parse=policy.status,conflicts=policy.evidence.conflicts,
        path="".join(actions),hits=hits,blocked_probes=blocked,used=used,agree=common,
        agree_blocked=joint_hit,first_calls=one,second_calls=two,recomputed=0,checks=checks,
        local_forwards=calls-advice,advice_forwards=advice,door_visible=visible,**events)


def cell(g,w,d,r,methods,models,reference):
    env=Inputs(g,w,r)
    values={}
    for m in methods:
        values[m]=receiver(env,d,m,models,reference[m])
    for m,x in values.items():
        a=x["path"]
        t=first_delta(a,values["mapper"]["path"])
        x.update(first_L=t,before_id=t if t>=0 and (x["found"]<0 or t<x["found"]) else -1)
        if m in ("I2","D2"):
            x["post_reject"]=first_delta(a,values[m[0]+"1"]["path"],x["reject"])
        if x!=reference[m]:
            changed={k:[x.get(k),reference[m].get(k)] for k in x.keys()|reference[m].keys()
                       if x.get(k)!=reference[m].get(k)}
            raise ValueError(f"group {g['id']} {r} {m} changed {changed}")
    return values


@lru_cache(maxsize=3)
def restored(names):
    result={}
    for name,h in names:
        path=ROOT/"models"/(name+".px")
        insist(filehash(path)==h,"different trained artifact")
        result[name]=decode_artifact(path.read_bytes())
    return result


def low_priority():
    if os.name=="nt":
        import ctypes
        kernel=ctypes.WinDLL("kernel32")
        kernel.SetPriorityClass(ctypes.c_void_p(-1),0x00004000)
    elif hasattr(os,"nice"):
        os.nice(5)


def verify_chunk(args):
    profile,idx,selected,key,roster,models,parents,folder=args
    started=timestamp()
    t0=time.monotonic()
    cpu=time.process_time()
    try:
        stage=RUNS/profile
        by={}
        ds={}
        for name,dest in [("sender",ds),("locked",by)]:
            spec,sha=parents[name]
            root=stage/name
            insist(valid(root,idx,spec) and filehash(root/f"{idx:05d}.ok")==sha,"invalid chunk")
            for x in unpack(root/f"{idx:05d}.jsonl.gz"):
                entry=x["g"] if name=="sender" else (x["g"],x["r"],x["m"])
                insist(entry not in dest,"duplicate row")
                dest[entry]=x
        h=hashlib.sha256()
        counts=Counter()
        artifacts=restored(models)
        for g in selected:
            i=g["id"]
            d=courier(g,ds[i])
            counts.update(senders=1,sender_ticks=d["steps"])
            h.update(canonical(d))
            w=load_target(g)
            for r in cases(g):
                ref={m:by[i,r,m] for m in roster}
                same=cell(g,w,d,r,roster,artifacts,ref)
                h.update(canonical(same))
                counts.update(conditions=1,receivers=len(same),
                              ticks=sum(x["steps"] for x in same.values()),
                              calls=sum(x["calls"] for x in same.values()))
        info=dict(key=key,index=idx,groups=[g["id"] for g in selected],matched=h.hexdigest(),
                  counts=counts,start=started,end=timestamp(),cpu_s=time.process_time()-cpu,
                  seconds=time.monotonic()-t0)
        if folder:
            dump(folder/f"{idx:05d}.ok",info)
        return info
    except Exception as e:
        if folder:
            dump(folder/f"{idx:05d}.{time.time_ns()}.failure.json",dict(key=key,started=started,
                       end=timestamp(),problem=str(e),traceback=traceback.format_exc()))
        raise


def subset(groups):
    strata=defaultdict(list)
    for g in groups:
        strata[g["family"],g["topology"],g["stress"]].append(g["id"])
    return {i for ids in strata.values() for i in (ids[0],ids[-1])}


def run(profile,workers,full,record):
    receipt=source(profile)
    rec=recipe(profile)
    groups=records(profile)
    space(True)
    start=time.monotonic()
    parents={s:(read(RUNS/profile/s/"config.json"),read(RUNS/profile/s/"complete.json"))
             for s in ("locked","sender")}
    for cfg,seal in parents.values():
        insist(digest(canonical(cfg))==seal["key"] and cfg["lock"]==rec["digest"] and
               cfg["shard_size"]==16 and not seal["exceptions"],"wrong shard identity")
    keep=set(range(len(groups))) if full else subset(groups)
    work=defaultdict(list)
    for i in sorted(keep):
        work[i//16].append(groups[i])
    names=tuple((m,filehash(ROOT/"models"/(m+".px"))) for m in rec["models"])
    mode="all" if full else "sample"
    stamp=dict(profile=profile,coverage=mode,lock=rec["digest"],source=filehash(__file__),
        outcome=filehash(receipt),stage_seals={s:filehash(RUNS/profile/s/"complete.json") for s in parents},
        methods=rec["methods"],environment=environment(),kept=sorted(keep),size=16)
    root=RUNS/"recheck"/(profile+"-"+mode) if record else None
    key=commit(root,stamp) if record else digest(canonical(stamp))
    pending=[]
    received={}
    for idx,selected in work.items():
        signatures={s:(seal["key"],seal["shards"][idx]) for s,(cfg,seal) in parents.items()}
        filename=f"{idx:05d}.ok"
        if record and (root/filename).is_file():
            part=read(root/filename)
            insist(part["key"]==key and part["groups"]==[g["id"] for g in selected] and
                   idx==part["index"],"bad replay checkpoint")
            for name,(s,h) in signatures.items():
                origin=RUNS/profile/name
                insist(valid(origin,idx,s) and filehash(origin/filename)==h,"changed raw input")
            received[idx]=part
        else:
            pending.append((profile,idx,selected,key,rec["methods"],names,signatures,root))
    print(profile,mode,len(keep),"groups",len(pending),"pending independent simulator batches",flush=True)
    if pending:
        pool=ProcessPoolExecutor(max_workers=workers,initializer=low_priority) if workers>1 else None
        try:
            results=pool.map(verify_chunk,pending) if pool else map(verify_chunk,pending)
            for i,part in enumerate(results,1):
                received[part["index"]]=part
                if len(received)%max(1,len(work)//12)==0 or i==len(pending):
                    print("Replayed",len(received),"/",len(work),flush=True)
                space()
        finally:
            if pool:
                pool.shutdown(cancel_futures=True)
    total=Counter()
    for part in received.values():
        total.update(part["counts"])
    expected=sum(len(cases(groups[i])) for i in keep)
    insist(total["senders"]==len(keep) and total["conditions"]==expected and
           total["receivers"]==len(rec["methods"])*expected,"partial check")
    if full:
        insist(total["receivers"]==read(REPORTS/f"{profile}-audit.json")["episodes"],"replay gap")
    if record:
        insist(not list(root.glob("*.failure.json")),"investigate a saved mismatch")
        index={f.name:filehash(f) for f in sorted(root.glob("*.ok"))}
        insist(len(index)==len(work),"unexpected checkpoints")
        result=dict(profile=profile,coverage=mode,inputs=filehash(root/"config.json"),
            segments=index,counts=total,workers_last=workers,passes=True,
            start=min(x["start"] for x in received.values()),end=max(x["end"] for x in received.values()),
            cpu_s=sum(x["cpu_s"] for x in received.values()),last_wall_s=time.monotonic()-start,
            independent="Sensor rendering, collision rules, timing, movement, source bearing and counters",
            shared="Original layout generators, committed policy implementations, fitted files and checkpoints")
        output=REPORTS/f"recheck-{profile}-{mode}.json"
        if output.exists():
            old=read(output)
            for k in ("last_wall_s","workers_last","cpu_s"):
                result[k]=old[k]
            insist(old==result,"existing draw check changed")
        else:
            dump(output,result)
        mark("python -B tools/recheck.py "+" ".join(sys.argv[1:]),start,[output,root/"config.json"],
             "python tools/receipts.py","Internal verification of the same locked inputs. No additional trials.")
    print("Raw receipt fields matched",dict(total),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile",required=True,choices=("confirm","replication"))
    cli.add_argument("--workers",type=int,default=1,choices=(1,2,3,4))
    cli.add_argument("--all",action="store_true",help="replay every case, default first and last in each stratum")
    cli.add_argument("--record",action="store_true",help="write resumable verification receipts")
    args=cli.parse_args()
    run(args.profile,args.workers,args.all,args.record)
