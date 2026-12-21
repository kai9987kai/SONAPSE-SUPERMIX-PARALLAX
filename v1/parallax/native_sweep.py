"""Observation-only comparison across Python, x64 and a standalone ARM64 process."""
from __future__ import annotations
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from multiprocessing.util import Finalize
import os
import time
import traceback
import ctypes as ct

import numpy as np

from .arm64_build import Bridge,build as build_arm
from .io import (ROOT,RUNS,REPORTS,read,dump,filehash,digest,canonical,mark,space,verify,timestamp,
                 environment,atomic)
from .jobs import program,commit,valid,unpack
from .native_build import compile_c,Output,NATIVE
from .native_check import Check,sender,REASONS
from .packet import ABSENT
from .partition import records
from .traces import source
from .worlds import conditions,load_target,Timeline


def host_arm64():
    """The guest Python interpreter may set PROCESSOR_ARCHITECTURE to AMD64."""
    if os.name!="nt":
        return False
    kernel=ct.WinDLL("kernel32")
    if hasattr(kernel,"IsWow64Process2"):
        guest,native=ct.c_uint16(),ct.c_uint16()
        if not kernel.IsWow64Process2(ct.c_void_p(-1),ct.byref(guest),ct.byref(native)):
            raise OSError("could not establish the host architecture")
        return native.value==0xaa64
    return "ARM" in environment()["processor"].upper()


def frames(tl,path):
    w=tl.reset()
    obs=[]
    prev=None
    for a in path:
        f,prev=tl.view(w,prev)
        obs.append(f)
        w.step("NSWE".index(a))
    if not w.done:
        raise ValueError("partial trajectory")
    return b"".join(obs)


class Peer:
    """ARM64 transport. A recorded command is used only to recreate the next observation."""
    def __init__(self,host,tol):
        self.host=host
        self.tol=tol
        self.maximum=dict(hidden_abs=0.,logits_abs=0.)

    def begin(self,tl,packet,mode,record,status,mismatch):
        self.inputs=frames(tl,record["path"])
        s,self.error,self.data=self.host.call(mode,packet,self.inputs)
        if s!=status:
            mismatch("arm64 packet",status,s)

    def compare(self,t,mode,frame,expected,p,mismatch):
        if self.inputs[220*t:220*(t+1)]!=frame:
            mismatch("arm64 frame",frame.hex(),self.inputs[220*t:220*(t+1)].hex())
        if 276*(t+1)>len(self.data):
            mismatch("arm64 step",expected["action"],self.error)
        o=Output.from_buffer_copy(self.data,t*276)
        for k,v in expected.items():
            if getattr(o,k)!=v:
                mismatch("arm64 "+k,v,getattr(o,k))
        if mode!=2:
            return
        states=np.frombuffer(self.data,"<f4",count=56,offset=t*276+52)
        for label,h,agent,y in (("local",states[:28],p.first,o.scores),
                               ("packet",states[28:],p.second,o.advice_scores)):
            err=float(np.abs(agent.h[0]-h).max())
            self.maximum["hidden_abs"]=max(self.maximum["hidden_abs"],err)
            if not err<=self.tol["hidden_abs"]:
                mismatch("arm64 "+label+" state",agent.h[0].tolist(),h.tolist())
            if label=="local" or o.active:
                err=float(np.abs(agent.logits[0]-np.ctypeslib.as_array(y)).max())
                self.maximum["logits_abs"]=max(self.maximum["logits_abs"],err)
                if not err<=self.tol["logits_abs"]:
                    mismatch("arm64 "+label+" scores",agent.logits[0].tolist(),list(y))


def finish(host):
    host.__exit__(None,None,None)


@lru_cache(maxsize=2)
def runtime(dll,arm):
    check=Check(dll,"sweep")
    host=Bridge(arm) if arm else None
    if host:
        Finalize(None,finish,args=(host,),exitpriority=10)
        if host.sizes!=[check.lib.px_size(k) for k in range(6)]:
            raise ValueError("ABI mismatch")
    return check,host


def segment(task):
    profile,key,idx,subset,src,dll,arm,sources=task
    start=time.monotonic()
    started=timestamp()
    cpu=time.process_time()
    folder=RUNS/"native-parity"/profile
    try:
        check,host=runtime(dll,arm)
        check.kind=f"sweep-{profile}-{idx:04d}"
        check.stats=Counter()
        check.maximum=dict(hidden_abs=0.,logits_abs=0.)
        peer=Peer(host,check.tol) if host else None
        by={}
        for stage,(size,token,files) in sources.items():
            stage_root=RUNS/profile/stage
            for j,seal in files:
                if not valid(stage_root,j,token) or filehash(stage_root/f"{j:05d}.ok")!=seal:
                    raise ValueError("recorded shard integrity")
                for r in unpack(stage_root/f"{j:05d}.jsonl.gz"):
                    if r["m"] in ("mapper","benefit"):
                        by[r["g"],r["r"],r["m"]]=r
        for g in subset:
            d=src[g["id"]]
            packet=bytes.fromhex(d["packet"])
            check.stats["sender_ticks"]+=sender(check.lib,g,d,host)
            check.stats["sender_packets"]+=1
            w=load_target(g)
            for r in conditions(g):
                tl=Timeline(g,r,w)
                for mode,m in ((1,"mapper"),(2,"benefit")):
                    check.check(tl,packet if mode==2 else ABSENT,mode,by[g["id"],r,m],peer)
            if g["id"]<3:
                r=conditions(g)[0]
                for bad in (b"abc",b"",b"\x80\xff\xff\xff"):
                    check.check(Timeline(g,r,w),bad,2,by[g["id"],r,"mapper"],peer)
                    check.stats["malformed_fallback"]+=1
        entry=dict(groups=len(subset),first=subset[0]["id"],last=subset[-1]["id"],key=key,
              x64=check.maximum,arm64=peer.maximum if peer else None,counts=check.stats,
              start=started,end=timestamp(),seconds=time.monotonic()-start,cpu=time.process_time()-cpu)
        dump(folder/f"{idx:04d}.ok",entry)
    except Exception as ex:
        dump(folder/f"{idx:04d}.{time.time_ns()}.failure.json",
             dict(key=key,message=str(ex),trace=traceback.format_exc(),started=started))
        raise


def sweep(profile,workers=2):
    start=time.monotonic()
    space(True)
    path=source(profile)
    parent=RUNS/profile
    groups=records(profile)
    donors=read(parent/"donors.json")
    arm=build_arm() if host_arm64() else None
    dll=compile_c()
    target=RUNS/"native-parity"/profile
    stages=["local","choices"] if profile=="development" else ["locked"]
    refs={}
    for stage in stages:
        p=parent/stage
        cfg=read(p/"config.json")
        header=read(p/"complete.json")
        if header["key"]!=digest(canonical(cfg)):
            raise ValueError("incorrect input stage")
        refs[stage]=(cfg["shard_size"],header["key"],header["shards"])
    chunk=64
    n=(len(groups)+chunk-1)//chunk
    params=dict(profile=profile,cohort=filehash(parent/"groups.json"),
        donors=filehash(parent/"donors.json"),inputs=filehash(path),groups=len(groups),
        methods=["mapper","benefit"],x64=filehash(dll),arm64=filehash(arm) if arm else None,
        engine=program([ROOT/"parallax"/p for p in ("native_check.py","native_sweep.py",
                "arm64_build.py","native_build.py")]+[NATIVE/p for p in
                ("parallax.c","parallax.h","tolerances.json","bench.c","windows_probe.c")]),
        environment=environment(),chunk=chunk,shards=n)
    key=commit(target,params)
    jobs=[]
    for i in range(n):
        group=groups[i*chunk:(i+1)*chunk]
        marker=target/f"{i:04d}.ok"
        if marker.exists():
            old=read(marker)
            if (old["key"],old["first"],old["last"],old["groups"])!=(
                key,group[0]["id"],group[-1]["id"],len(group)):
                raise ValueError("corrupt native resume point")
            continue
        selected={k:(size,token,[(j,marks[j]) for j in range(
                    group[0]["id"]//size,group[-1]["id"]//size+1)])
                    for k,(size,token,marks) in refs.items()}
        jobs.append((profile,key,i,group,{g["id"]:donors[g["id"]] for g in group},dll,arm,selected))
    print(profile,"x64 + ARM64" if arm else "host only",n-len(jobs),"of",n,"segments already verified",flush=True)
    if jobs:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i,_ in enumerate(pool.map(segment,jobs),1):
                space()
                if i%max(1,n//12)==0 or i==len(jobs):
                    print(profile,"native",n-len(jobs)+i,"of",n,flush=True)
    if any(target.glob("*.failure.json")):
        raise RuntimeError("inspect preserved native failures")
    markers=[target/f"{i:04d}.ok" for i in range(n)]
    entries=[read(p) for p in markers]
    totals=Counter()
    for x in entries:
        totals.update(x["counts"])
    expected=sum(len(conditions(g)) for g in groups)
    if (totals["sender_packets"]!=len(groups) or totals["mapper_episodes"]!=expected
        or totals["benefit_episodes"]!=expected+9):
        raise ValueError("native coverage")
    result=dict(profile=profile,config=filehash(target/"config.json"),full_groups=len(groups),
        segments=[filehash(p) for p in markers],counts=totals,
        maxima={k:{m:max(x[k][m] for x in entries) for m in ("hidden_abs","logits_abs")}
                for k in (("x64","arm64") if arm else ("x64",))},
        source=params["engine"],tolerances=read(NATIVE/"tolerances.json"),
        worker_seconds=sum(x["seconds"] for x in entries),workers_last=workers,
        from_utc=min(x["start"] for x in entries),until_utc=max(x["end"] for x in entries),
        last_wall_seconds=time.monotonic()-start,passed=True)
    out=REPORTS/f"native-paired-{profile}.json"
    if out.exists():
        old=read(out)
        for k in ("workers_last","last_wall_seconds"):
            result[k]=old[k]
        if old!=result:
            raise ValueError("native confirmations changed")
    dump(out,result)
    mark(f"python -m parallax parity --profile {profile} --workers {workers}",start,
         [out,target/"config.json"],"python -m unittest discover -s tests -v",
         "Only the APEX packet estimator is ported. Full APEX navigation stays in Python.")
    print(totals,result["maxima"],flush=True)
    return result
