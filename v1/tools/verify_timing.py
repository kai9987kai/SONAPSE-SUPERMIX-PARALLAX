"""Recalculate deployment byte totals and paired latency statistics from the measurement files.

Works on a different host without compiling C or invoking the tested policies.
Percentiles use sorted integer counter readings with linear interpolation.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import ROOT,PILOT,REPORTS,RUNS,filehash,read
from tools.verify_replays import conditions,raw,check
import numpy as np

ARCHES=("arm64","x64")
METHODS=("core28","mapper","benefit","paired_vs_core","paired_vs_mapper")


def footprint(arch):
    meta=read(REPORTS/("build-arm64.json" if arch=="arm64" else "build-parallax.json"))
    grow=0 if arch=="arm64" else 8
    frames=meta["stack"]
    paths=[("px_step",f) for f in ("select_move","local_mask","update")]
    paths.extend(("px_step","forward",f) for f in ("recurrent","linear_input"))
    sizes=[sum(frames[f]+grow for f in path) for path in paths]
    stack=max(sizes)
    # Both ABI probes exported the same object sizes. Charge the entire application
    # call chain even though some live frames are also present in the single GRU.
    x=read(REPORTS/"native.json")["footprint"]
    arm=read(REPORTS/"native-arm64.json")["footprint"]
    abi=x["sizes"]
    for field in ("receiver","scratch","diagnostics","sender","evidence"):
        check(abi[field]==arm[field],"ABI mismatch "+field)
    check(x["packed_bytes"]==arm["packed_core"]==(PILOT/"ascent/core28_v1.pico").stat().st_size,
          "packed weight size")
    check(x["packed_sender"]==(PILOT/"apex/w4.apex").stat().st_size,"packed sender size")
    check(abi["expanded_float32"]==arm["expanded_core"]==4*x["parameters"],"unpacked model")
    check(x["wire"]==arm["wire"]==4 and x["caller_input_bytes"]==arm["input"]==55*4,"I/O ABI")
    common=(28+28+4)*4
    check(common==sum(x["reference"].values())==arm["core_state_and_outputs_subtracted"],"shared bytes")
    cold=sum(abi[f] for f in ("receiver","scratch","diagnostics"))+4
    extra=cold-common+stack
    full=cold+stack+abi["expanded_float32"]+55*4
    if arch=="arm64":
        expected=arm["peak_application_stack"],arm["additional_mutable"],arm["ram_with_expanded_weights"]
        lookup=arm["explicit_luts"]+arm["additional_learned"]
        resident=arm["code_bytes"],arm["read_only_section"],arm["static_mutable"]
        check(not arm["heap"],"heap")
    else:
        expected=x["application_stack_estimate"],x["additional_with_entire_application_stack"],x["full_ram_without_crt"]
        lookup=x["explicit_lut_bytes"]+x["extra_learned"]
        resident=x["code_bytes"],x["rdata"],x["static_mutable"]
        check(not x["heap_bytes"],"heap")
    check((stack,extra,full)==expected,"mutable bytes "+arch)
    check(extra<=1024 and lookup<=1024,"over budget")
    check(resident==tuple(meta["sections"].get(k,0) for k in (".text",".rdata",".data")),"sections "+arch)
    return dict(stack=stack,deepest_chain=list(paths[sizes.index(stack)]),additional=extra,
                ram=full,learned_and_tables=lookup,sections=resident)


def compare(samples,freq,expected,scope):
    check(freq>0 and len(samples)>0,"bad counter metadata")
    x=sorted(int(v) for v in samples)
    for key,p in (("median_us",50),("p95_us",95)):
        idx,rem=divmod((len(x)-1)*p,100)
        want=(x[idx]*(100-rem)+x[min(len(x)-1,idx+1)]*rem)*10_000/freq
        check(abs(expected[key]-want)<1.e-8,scope+" "+key)
    if "n" in expected:
        check(len(x)==expected["n"],scope+" sample count")


def stats(mat,frequency,records):
    check(mat.ndim==2 and mat.shape[1]==3 and mat.dtype==np.uint64,"raw clock matrix")
    check(int(mat.max())<=frequency,"counter discontinuity")
    # Subtract in signed space. Zero tick resolution is allowed.
    base,mapper,candidate=mat.astype(np.int64).T
    for k,values in zip(METHODS,(base,mapper,candidate,candidate-base,candidate-mapper),strict=True):
        compare(values,frequency,records[k],k)


def validate(initial=False):
    spec=read(ROOT/"native/tolerances.json")
    n=spec["sample_episodes"]
    warm=spec["warmup_episodes"]
    reps=spec["latency_repetitions"]
    groups=read(RUNS/"development/groups.json")["groups"][:n]
    take={i:conditions(g)[0] for i,g in enumerate(groups)}
    sequences={}
    for _,part in raw(RUNS/"development/choices"):
        for r in part:
            i=r["g"]
            if i in take and r["m"]=="benefit" and r["r"]==take[i]:
                check(i not in sequences,"duplicate prefix")
                sequences[i]=(r["steps"],r["used"])
    check(len(sequences)==n,"missing prefix")
    sizes=np.array([sequences[i] for i in range(n)])
    total,active=map(int,sizes.sum(0))
    out=dict(episodes=n,decisions=total,active=active,samples=total*reps)
    for arch in ARCHES:
        arm=arch=="arm64"
        name="native-arm64" if arm else "latency"
        path=REPORTS/("latency-arm64-ticks.npz" if arm else "latency-ticks.npz")
        info=read(REPORTS/(name+".json"))
        if arm:
            check(info["raw"]==filehash(path) and info["tested_exe"]==read(REPORTS/"build-arm64.json")["probe"],
                  "ARM64 timing identity")
        else:
            check(info["source"]==filehash(ROOT/"native/bench.c"),"x64 timing harness")
        check(info["samples_per_method"]==total*reps and info["episodes"]==n and
              info["warmup" if arm else "warmup_episodes"]==warm and
              info["repeats" if arm else "repetitions"]==reps,"paired design")
        rows=dict(**info["methods"],paired_vs_core=info["diff_vs_core"],paired_vs_mapper=info["diff_vs_mapper"])
        with np.load(path,allow_pickle=False) as z:
            values=z["ticks"]
            check(len(values)==total*reps,"tick count")
            stats(values,info["ticks_per_second"],rows)
        out[arch]=dict(footprint=footprint(arch),first_ticks=filehash(path))
    if initial:
        return out
    path=REPORTS/"post-timing.npz"
    post=read(REPORTS/"post-timing.json")
    check(post["raw"]==filehash(path) and post["program"]==filehash(ROOT/"tools/post_timing.py"),"post timing")
    check(post["x64"]==read(REPORTS/"build-bench.json")["binary_sha256"] and
          post["arm64"]==read(REPORTS/"build-arm64.json")["probe"],"post binary")
    check((post["episodes"],post["repeats"],post["warmup"],post["distinct_decisions"])==
          (n,reps,warm,total),"post design")
    with np.load(path,allow_pickle=False) as z:
        tags=z["active"]
        check(tags.dtype==np.bool_ and tags.shape==(total*reps,) and
              np.array_equal(tags,np.tile(tags[:total],reps)),"different repeated call schedule")
        offset=0
        for steps,used in sizes:
            check(sum(map(int,tags[offset:offset+steps]))==used,"unexpected active duration")
            offset+=steps
        for arch in ARCHES:
            mat=z[arch]
            for label,sel in (("all",slice(None)),("two_forwards",tags),("one_forward",~tags)):
                stats(mat[sel],post["ticks_per_second"][arch],post["timings"][arch][label])
    out["second_ticks"]=filehash(path)
    return out


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--initial",action="store_true",help="check only the original concurrent-load timings")
    print(validate(cli.parse_args().initial))
