"""True C99 deployment checks. Physical episodes compare all decision outputs, then advance."""
from __future__ import annotations
import ctypes as ct
from collections import Counter
import os
import sys
import subprocess
import time
import numpy as np

from .io import ROOT,RUNS,REPORTS,read,dump,verify,digest,filehash,mark,timestamp
from .native_build import (compile_c,library,NATIVE,Output,P,B,Z,I)
from .partition import records
from .paired import controller
from .packet import encode,ABSENT,FULL
from .worlds import load_target,Timeline,conditions
from .runner import deploy
from .jobs import verified

REASONS={"local":0,"revoked":1,"local solution":2,"agree":3,"test disputed exit":4,
         "corrected task move":5,"local task move":6}


def parser(lib):
    word=ct.c_uint32()
    b=ct.create_string_buffer(4)
    n=0
    for mask in (None,0,FULL,*(1<<i for i in range(25))):
        code=0xffffffff if mask is None else mask
        if lib.px_encode(code,b) or b.raw!=encode(mask):
            raise ValueError("packet encoding")
        if lib.px_decode(b,4,ct.byref(word))!=int(mask is not None) or word.value!=code:
            raise ValueError("packet decoding")
        n+=1
    if not lib.px_encode(FULL+1,b):
        raise ValueError("mask above 25 bits accepted")
    for data in [b"",b"abc",b"abcde",b"\1\0\0\0",*(int((1<<i)|(1<<25)).to_bytes(4,"little") for i in range(26,32))]:
        if lib.px_decode(data,len(data),ct.byref(word))!=-1 or word.value!=0xffffffff:
            raise ValueError("bad packet accepted")
        n+=1
    return n+1


def sender(lib,g,d,peer=None):
    expected,steps=deploy(g,trace=True)
    state=ct.create_string_buffer(lib.px_size(4))
    lib.px_sender_init(state)
    for frame in steps:
        motion=frame["executed"]
        result=lib.px_observe(state,frame["raw"],motion.index(1) if 1 in motion else -1)
        if result:
            raise ValueError("sender frame rejected")
    b=ct.create_string_buffer(4)
    if lib.px_finish(state,b) or b.raw.hex()!=expected["packet"] or expected["packet"]!=d["packet"]:
        raise ValueError("wire parity")
    if lib.px_finish(state,b)!=-1 or lib.px_observe(state,0,-1)!=-1:
        raise ValueError("post-disconnect observation")
    if peer is not None and peer.sender(steps)!=b.raw:
        raise ValueError("ARM64 sender wire mismatch")
    return len(steps)


class Check:
    def __init__(self,path,kind):
        self.kind=kind
        self.lib,self.model=library(path)
        self.tol=read(NATIVE/"tolerances.json")
        self.stats=Counter()
        self.maximum={"hidden_abs":0.,"logits_abs":0.}
        self.state=ct.create_string_buffer(self.lib.px_size(0))
        self.work=ct.create_string_buffer(self.lib.px_size(1))
        self.out=Output()
        self.backup=ct.create_string_buffer(len(self.state))
        self.other=ct.create_string_buffer(len(self.state))
        self.arr=np.frombuffer(self.state,np.float32,56)
        self.stats["parser_cases"]=parser(self.lib)

    def check(self,tl,packet,mode,record,peer=None):
        name=("raw","mapper","benefit")[mode]
        p=controller(name,"mapper")
        p.reset(packet)
        s=self.state
        lib=self.lib
        lib.px_init(s,mode)
        status=lib.px_reset(s,packet,len(packet))
        if status!={"valid":1,"invalid":-1,"absent":0}[p.status if mode==2 else
                 ("invalid" if len(packet)!=4 else "absent" if packet==ABSENT else "valid")]:
            raise ValueError("parse status")
        w=tl.reset()
        prev=None
        frames=[]
        actions=[]
        o=self.out
        first_legal=None
        def mismatch(field,py,c):
            dest=REPORTS/f"first-mismatch-{self.kind}.json"
            if not dest.exists():
                dump(dest,dict(group=tl.g["id"],regime=tl.regime,method=name,t=w.t,
                     field=field,python=py,native=c,packet=packet.hex(),obs=[f.hex() for f in frames]))
            raise ValueError(f"{field} at {tl.g['id']} {tl.regime} {name} {w.t}: {py} vs {c}")
        if peer is not None:
            peer.begin(tl,packet,mode,record,status,mismatch)
        while not w.done:
            frame,prev=tl.view(w,prev)
            frames.append(frame)
            before=p.calls
            cmd=p.step(frame)
            log=p.log
            if w.t==2:
                lib.px_copy(self.backup,s)
            a=lib.px_step(s,self.model,frame,self.work,ct.byref(o))
            if w.t==2:
                lib.px_copy(self.other,self.backup)
                extra=Output()
                val=lib.px_step(self.other,self.model,frame,self.work,ct.byref(extra))
                if val!=a or s.raw!=self.other.raw or bytes(o)!=bytes(extra):
                    mismatch("snapshot",cmd,val)
                self.stats["snapshots"]+=1
            expected=dict(action=cmd,calls=p.calls-before,probe=int(log["probe"]))
            if mode==2:
                expected.update(local_gru=log["local_gru"],donor=-1 if log["donor"] is None else log["donor"],
                        fallback=log["fallback"],active=int(log["active"]),reject=int(log["reject"]),
                        reason=REASONS[log["why"]],known=p.evidence.known,bits=p.evidence.bits,axes=p.evidence.axes)
            if mode==1:
                expected.update(known=p.evidence.known,bits=p.evidence.bits,axes=p.evidence.axes)
            if a!=cmd:
                mismatch("command",cmd,a)
            for k,v in expected.items():
                if getattr(o,k)!=v:
                    mismatch(k,v,getattr(o,k))
            if peer is not None:
                peer.compare(w.t,mode,frame,expected,p,mismatch)
            self.stats["calls"]+=o.calls
            self.stats["ticks"]+=1
            self.stats[name+"_ticks"]+=1
            if mode==2:
                self.stats["rejections"]+=o.reject
                self.stats["probes"]+=o.probe
                self.stats["packet_use_ticks"]+=o.active
                for key,agent,h,logits in (("local",p.first,self.arr[:28],o.scores),
                                            ("donor",p.second,self.arr[28:],o.advice_scores)):
                    err=float(np.abs(agent.h[0]-h).max())
                    self.maximum["hidden_abs"]=max(self.maximum["hidden_abs"],err)
                    if not err<=self.tol["hidden_abs"]:
                        mismatch(key+" hidden",agent.h[0].tolist(),h.tolist())
                    if key=="donor" and not o.active:
                        continue
                    err=float(np.abs(agent.logits[0]-np.ctypeslib.as_array(logits)).max())
                    self.maximum["logits_abs"]=max(self.maximum["logits_abs"],err)
                    if not err<=self.tol["logits_abs"]:
                        mismatch(key+" logits",agent.logits[0].tolist(),list(logits))
            actions.append("NSWE"[a])
            w.step(a)
        end=(int(w.success),w.t,"".join(actions))
        if record is not None:
            target=(record["win"],record["steps"],record["path"])
            if end!=target:
                mismatch("terminal",target,end)
        self.stats[name+"_episodes"]+=1
        self.stats["wins"]+=int(w.success)
        return b"".join(frames)


def sample(profile,limit):
    if profile=="confirm":
        from .protocol import verify_coverage
        verify_coverage(profile)
        if not (REPORTS/"confirm-results.json").exists():
            raise ValueError("confirmation sample unavailable until unsealed")
    groups=records(profile)[:limit]
    subset={g["id"] for g in groups}
    donors=read(RUNS/profile/"donors.json")
    stage_list=("local","choices") if profile=="development" else ("locked",)
    by={}
    for stage in stage_list:
        for r in verified(RUNS/profile/stage):
            if r["g"] in subset and r["m"] in ("benefit","mapper"):
                by[r["g"],r["r"],r["m"]]=r
    return groups,donors,by


def parity(profile="development",limit=512,san=False):
    t=time.monotonic()
    verify()
    kind=profile+("-san" if san else "")
    check=Check(compile_c(san),kind)
    groups,donors,by=sample(profile,limit)
    for g in groups:
        d=donors[g["id"]]
        x=bytes.fromhex(d["packet"])
        check.stats["sender_ticks"]+=sender(check.lib,g,d)
        check.stats["sender_packets"]+=1
        w=load_target(g)
        for r in conditions(g):
            tl=Timeline(g,r,w)
            for mode,m in ((1,"mapper"),(2,"benefit")):
                check.check(tl,x if mode==2 else ABSENT,mode,by[g["id"],r,m])
        if g["id"]<3:
            reg=conditions(g)[0]
            for bad in (b"abc",b"",b"\x80\xff\xff\xff"):
                check.check(Timeline(g,reg,w),bad,2,by[g["id"],reg,"mapper"])
                check.stats["malformed_fallback"]+=1
        if (g["id"]+1)%64==0:
            print(kind,g["id"]+1,"groups",check.maximum,flush=True)
    result=dict(profile=profile,groups=len(groups),type="UBSan traps" if san else "strict",
            sha256=filehash(NATIVE/"parallax.c"),tolerances=check.tol,max_error=check.maximum,
            counts=check.stats,seconds=time.monotonic()-t,passed=True,when=timestamp())
    dump(REPORTS/f"parity-{kind}.json",result)
    print(result,flush=True)
    return result


def timings():
    t=time.monotonic()
    cfg=read(NATIVE/"tolerances.json")
    lib,model=library(compile_c(bench=True))
    lib.px_bench.argtypes=[P,B,B,Z,ct.c_uint,P]
    lib.px_bench.restype=I
    lib.px_frequency.restype=ct.c_uint64
    freq=lib.px_frequency()
    groups,donors,by=sample("development",cfg["sample_episodes"])
    cases=[]
    for i,g in enumerate(groups):
        r=conditions(g)[0]
        w=load_target(g)
        tl=Timeline(g,r,w)
        obs=[]
        prev=None
        path=by[i,r,"benefit"]["path"]
        for cmd in path:
            frame,prev=tl.view(w,prev)
            obs.append(frame)
            w.step("NSWE".index(cmd))
        cases.append((bytes.fromhex(donors[i]["packet"]),b"".join(obs),len(obs)))
    times=[]
    def run(idx,offset):
        packet,obs,n=cases[idx]
        ticks=np.zeros((n,3),np.uint64)
        if lib.px_bench(model,packet,obs,n,offset,ticks.ctypes.data):
            raise ValueError("benchmark failed")
        return ticks
    for i in range(cfg["warmup_episodes"]):
        run(i,i)
    for rep in range(cfg["latency_repetitions"]):
        for idx in range(len(cases)):
            times.append(run(idx,idx+rep))
    mat=np.concatenate(times)
    np.savez_compressed(REPORTS/"latency-ticks.npz",ticks=mat)
    us=mat.astype(float)*(1.e6/freq)
    def quantile(x):
        return dict(median_us=float(np.median(x)),p95_us=float(np.quantile(x,.95)))
    result=dict(timing="Paired calls with identical 55-float inputs, rotating order, single decision, preallocated",
        warmup_episodes=cfg["warmup_episodes"],episodes=len(cases),repetitions=cfg["latency_repetitions"],
        samples_per_method=len(mat),ticks_per_second=freq,clock="QPC" if os.name=="nt" else "CLOCK_MONOTONIC",
        methods={k:quantile(us[:,i]) for i,k in enumerate(("core28","mapper","benefit"))},
        diff_vs_core=quantile(us[:,2]-us[:,0]),diff_vs_mapper=quantile(us[:,2]-us[:,1]),
        source=filehash(NATIVE/"bench.c"),seconds=time.monotonic()-t)
    dump(REPORTS/"latency.json",result)
    print(result)


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("--profile",default="development")
    cli.add_argument("--limit",type=int,default=512)
    cli.add_argument("--san",action="store_true")
    cli.add_argument("--timing",action="store_true")
    args=cli.parse_args()
    timings() if args.timing else parity(args.profile,args.limit,args.san)
