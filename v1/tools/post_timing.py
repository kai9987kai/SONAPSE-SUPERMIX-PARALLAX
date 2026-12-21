"""Supplementary paired latency on the identical development prefixes after the campaigns."""
from __future__ import annotations
import ctypes as ct
import io
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (ROOT,RUNS,REPORTS,dump,read,mark,atomic,filehash,digest,
                         space,timestamp,environment,verify)
import numpy as np
from parallax.arm64_build import Bridge, build as arm
from parallax.native_build import compile_c,library,P,B,Z,I
from parallax.native_check import sample
from parallax.native_sweep import frames,host_arm64
from parallax.worlds import conditions,Timeline
from parallax.paired import controller


def quant(a):
    return dict(n=len(a),median_us=float(np.median(a)),p95_us=float(np.quantile(a,.95)))


def paired(x,active):
    y=x.astype(float)
    result={}
    for k,mask in (("all",slice(None)),("two_forwards",active),("one_forward",~active)):
        mat=y[mask]
        result[k]={name:quant(mat[:,i]) for i,name in enumerate(("core28","mapper","benefit"))}
        result[k]["paired_vs_mapper"]=quant(mat[:,2]-mat[:,1])
        result[k]["paired_vs_core"]=quant(mat[:,2]-mat[:,0])
    return result


def run():
    verify()
    space(True)
    if not host_arm64():
        raise RuntimeError("Requires the original x64 guest and Windows ARM64 host")
    start=time.monotonic()
    begin=timestamp()
    for name in ("confirm","replication"):
        if not read(REPORTS/f"native-paired-{name}.json")["passed"] or not read(
                REPORTS/f"recheck-{name}-all.json")["passes"]:
            raise RuntimeError("run after the full verification campaigns")
    cfg=read(ROOT/"native/tolerances.json")
    groups,donors,by=sample("development",cfg["sample_episodes"])
    records=[]
    tags=[]
    for i,g in enumerate(groups):
        k=conditions(g)[0]
        reference=by[i,k,"benefit"]
        msg=bytes.fromhex(donors[i]["packet"])
        seq=frames(Timeline(g,k),reference["path"])
        p=controller("benefit","mapper")
        p.reset(msg)
        count=0
        for t,a in enumerate(reference["path"]):
            command=p.step(seq[t*220:(t+1)*220])
            if "NSWE"[command]!=a:
                raise ValueError("factual prefix drift")
            tags.append(bool(p.log["active"]))
            count+=int(tags[-1])
        if count!=reference["used"]:
            raise ValueError("call tag drift")
        records.append((msg,seq))
    expected=read(REPORTS/"build-bench.json")["binary_sha256"]
    arm_file=arm()
    dll=compile_c(bench=True)
    if filehash(dll)!=expected or filehash(arm_file)!=read(REPORTS/"native-arm64.json")["tested_exe"]:
        raise ValueError("different benchmark binaries")
    lib,model=library(dll)
    lib.px_bench.argtypes=[P,B,B,Z,ct.c_uint,P]
    lib.px_bench.restype=I
    lib.px_frequency.restype=ct.c_uint64
    repeats=cfg["latency_repetitions"]
    warmup=cfg["warmup_episodes"]
    def x64(msg,x,i):
        n=len(x)//220
        out=np.empty((n,3),np.uint64)
        if lib.px_bench(model,msg,x,n,i,out.ctypes.data):
            raise ValueError("x64 timing error")
        return out
    samples={}
    rates={}
    with Bridge(arm_file) as box:
        for name,fn,freq in (("arm64",box.bench,box.freq),("x64",x64,int(lib.px_frequency()))):
            for i in range(warmup):
                fn(*records[i],i)
            arr=np.concatenate([fn(*obs,i+r) for r in range(repeats) for i,obs in enumerate(records)])
            if len(arr)!=len(tags)*repeats or np.max(arr)>freq:
                raise ValueError("timing sample")
            samples[name]=arr
            rates[name]=freq
    samples["active"]=np.tile(tags,repeats)
    buf=io.BytesIO()
    np.savez_compressed(buf,**samples)
    packed=atomic(REPORTS/"post-timing.npz",buf.getvalue())
    results={k:paired(samples[k]*(1.e6/v),samples["active"]) for k,v in rates.items()}
    summary=dict(start=begin,end=timestamp(),environment=environment(),timings=results,
         prefixes_sha256=digest(b"".join(p+x for p,x in records)),warmup=warmup,
         distinct_decisions=len(tags),episodes=len(records),repeats=repeats,
         ticks_per_second=rates,raw=filehash(packed),program=filehash(__file__),
         x64=expected,arm64=filehash(arm_file),scope="Repeated paired decision timing after this project's large jobs. Other host activity and scheduler state are uncontrolled. Active labels come from the fixed candidate trace. Timer covers px_step.")
    receipt=dump(REPORTS/"post-timing.json",summary)
    mark("python -B tools/post_timing.py",start,[receipt,packed],"python -B tools/final_check.py",
         "A repeat measurement under different system load. Earlier measurements are preserved.")
    for k in results:
        print(k,results[k]["all"],flush=True)


if __name__=="__main__":
    run()
