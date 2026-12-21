"""Package the tested C99 source and measured deployment accounting."""
import ctypes as ct
import csv
import os
import shutil
import subprocess
import sys
import time
import numpy as np

from .io import ROOT, PILOT, RUNS, REPORTS, read, dump, filehash, verify, mark, atomic,space
from .native_build import NATIVE, BUILD, library,compile_c,Output
from .native_check import Check, sample
from .worlds import Timeline,load_target,target,conditions
from .trial import trial


def fixture_parity(path):
    check=Check(path,"pilot-v1")
    for panel,case in (("stress",26),("twins",19)):
        with (PILOT/panel/"episodes.csv").open(encoding="utf8") as f:
            row,=(r for r in csv.DictReader(f) if int(r["case"])==case)
        g=dict(mask=int(row["mask"]),other=int(row["changed"]),id=case)
        d=dict(packet=row.get("d_sent",row.get("sent")),win=int(row.get("d_win",row.get("donor_win"))))
        for reg in ("persistent","random"):
            tl=Timeline(g,reg,target(int(row["target"])))
            for i,name in ((1,"mapper"),(2,"benefit")):
                rec=trial(tl,d,name)
                check.check(tl,bytes.fromhex(rec["packet"]),i,rec)
    return dict(counts=check.stats,maxima=check.maximum)


def batch_latency(path):
    """Second clock. Include the state reset and call boundary in each episode batch."""
    lib,m=library(path)
    cfg=read(NATIVE/"tolerances.json")
    rows,donors,by=sample("development",cfg["sample_episodes"])
    frames=[]
    for g in rows:
        k=conditions(g)[0]
        tl=Timeline(g,k)
        w=tl.reset()
        prev=None
        obs=[]
        for a in by[g["id"],k,"benefit"]["path"]:
            frame,prev=tl.view(w,prev)
            obs.append(frame)
            w.step("NSWE".index(a))
        frames.append((bytes.fromhex(donors[g["id"]]["packet"]),b"".join(obs),len(obs)))
    items=[]
    s=ct.create_string_buffer(lib.px_size(0))
    work=ct.create_string_buffer(lib.px_size(1))
    out=Output()
    for rep in range(-1,cfg["latency_repetitions"]):
        for i,(packet,frame,n) in enumerate(frames):
            if rep<0 and i>=cfg["warmup_episodes"]:
                break
            row=[0.,0.,0.]
            for j in range(3):
                mode=(rep+i+j)%3
                lib.px_init(s,mode)
                start=time.perf_counter_ns()
                score=lib.px_replay(s,m,packet,frame,n,1,work,ct.byref(out))
                elapsed=time.perf_counter_ns()-start
                if score<0:
                    raise ValueError("native replay failed")
                row[mode]=elapsed/1000/n
            if rep>=0:
                items.append(row)
    a=np.array(items)
    result=dict(samples=len(a),units="mean microseconds per tick within one episode, includes reset",
         methods={name:dict(median=float(np.median(a[:,i])),p95=float(np.quantile(a[:,i],.95)))
                 for i,name in enumerate(("core28","mapper","benefit"))})
    dump(REPORTS/"latency-replay.json",result)
    return result


def footprint(lib):
    size=[lib.px_size(i) for i in range(6)]
    desc=read(REPORTS/"build-parallax.json")
    stack=desc["stack"]
    target=all(k in stack for k in ("px_step","forward","recurrent","select_move"))
    # Count the complete driver chain, including one 8-byte return address per frame.
    shared=stack.get("forward",0)+max(stack.get("recurrent",0),stack.get("linear_input",0))+16
    driver=stack.get("px_step",0)+8
    private=max((stack.get(k,0) for k in ("update","local_mask","select_move")),default=0)+8
    peak=driver+max(private,shared)
    nonstack=sum(size[:3])+4-(112+112+16)
    return dict(sizes=dict(zip(("receiver","scratch","diagnostics","expanded_float32","sender","evidence"),size)),
         caller_input_bytes=220,wire=4,reference=dict(hidden=112,next_hidden=112,logits=16),
         heap_bytes=0,static_mutable=0,additional_nonstack=nonstack,
         additional_with_entire_application_stack=nonstack+peak if target else None,
         additional_excluding_common_gru_stack=nonstack+driver+private if target else None,
         application_stack_estimate=peak if target else None,
         stack_note="Clang x64 static frames plus return addresses. Common import internals, OS and emulation stacks excluded. "
         "Training and benchmark harnesses excluded. The two GRU calls are serial. Caller observation is shared.",
         code_bytes=desc["sections"].get(".text"),rdata=desc["sections"].get(".rdata"),
         explicit_lut_bytes=12,extra_learned=0,packed_bytes=4888,packed_sender=5008,
         expanded_sender=27792,parameters=7256,strict_compiler=desc["compiler"],
         full_ram_without_crt=(sum(size[:3])+4+220+size[3]+peak if target else None),
         application_budget_pass=bool(target and nonstack+peak<=1024),
         tested_build_sha256=desc["binary_sha256"])


def export(recheck=True):
    t=time.monotonic()
    space(True)
    verify()
    if recheck:
        for args in ([],["--san"],["--timing"]):
            subprocess.run([sys.executable,"-B","-u","-m","parallax.native_check",*args],cwd=ROOT,check=True)
    dll=compile_c()
    lib,_=library(dll)
    sha=filehash(NATIVE/"parallax.c")
    for name in ("parity-development","parity-development-san"):
        info=read(REPORTS/(name+".json"))
        if not info["passed"] or info["sha256"]!=sha or info["groups"]!=512:
            raise ValueError("unverified native component")
    info=dict(footprint=footprint(lib),pilot_inputs=fixture_parity(dll),batch_latency=batch_latency(dll),
              latency=read(REPORTS/"latency.json"),sanitized=read(REPORTS/"parity-development-san.json"),
              development=read(REPORTS/"parity-development.json"))
    dest=ROOT/"export"/"c99"
    dest.mkdir(exist_ok=True,parents=True)
    for src in (NATIVE/"parallax.c",NATIVE/"parallax.h",NATIVE/"bench.c",NATIVE/"tolerances.json",
                PILOT/"ascent"/"core28_v1.pico"):
        atomic(dest/src.name,src.read_bytes())
    for pkg in ("ascent","apex"):
        atomic(dest/("LICENSE-"+pkg),(PILOT/pkg/"LICENSE").read_bytes())
    manifest=dump(dest/"manifest.json",{p.name:filehash(p) for p in sorted(dest.iterdir())
                                       if p.is_file() and p.name!="manifest.json"})
    report=dump(REPORTS/"native.json",info)
    mark("python -m parallax export --format c99"+("" if recheck else " --from-measurements"),
         t,[manifest,report],"python -m unittest discover -s tests -v",
         "Measured x64 C99 under Windows on Arm. Confirmed parity only for the recorded samples.")
    print(info["footprint"])
