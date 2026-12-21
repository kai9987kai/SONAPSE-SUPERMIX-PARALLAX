"""Direct Windows ARM64 QPC measurements, outside the 64-bit x86 Python process."""
from __future__ import annotations
import io
import time
import numpy as np
from .arm64_build import build,Bridge
from .io import ROOT,REPORTS,RUNS,mark,atomic,dump,read,filehash
from .native_check import sample
from .native_sweep import frames,host_arm64
from .worlds import Timeline,conditions


def footprint(meta,sizes):
    f=meta["stack"]
    # AArch64 return addresses are held in LR or the function's saved stack frame.
    if set(f)-{"px_size","px_unpack","matrix","half","px_decode","px_encode","px_sender_init",
               "px_observe","update","px_finish","px_init","px_reset","px_copy","px_step",
               "forward","local_mask","select_move","px_replay","linear_input","recurrent"}:
        raise ValueError("review new non-inlined stack frames before using this estimate")
    peak=f["px_step"]+max(f["forward"]+max(f["linear_input"],f["recurrent"]),
                          f["local_mask"],f["select_move"],f["update"])
    state,scratch,out,weights,sender,evidence=sizes
    live=state+scratch+out+4
    extra=live+peak-240
    return dict(receiver=state,scratch=scratch,diagnostics=out,sender=sender,evidence=evidence,
        wire=4,input=220,expanded_core=weights,packed_core=4888,peak_application_stack=peak,
        static_mutable=0,heap=0,core_state_and_outputs_subtracted=240,additional_mutable=extra,
        ram_with_expanded_weights=live+peak+220+weights,code_bytes=meta["sections"][".text"],
        read_only_section=meta["sections"][".rdata"],explicit_luts=12,additional_learned=0,
        estimated_budget_pass=extra<=1024,scope="AArch64 Windows. Static object frames including "
        "compiler saves. Excludes imported CRT internals, OS, test transport and profiler.")


def measure():
    start=time.monotonic()
    if not host_arm64():
        raise RuntimeError("ARM64 Windows required for direct ARM timing")
    cfg=read(ROOT/"native/tolerances.json")
    parity=read(REPORTS/"native-paired-development.json")
    binary=build()
    prior=read(RUNS/"native-parity/development/config.json")
    if ("arm64" not in parity["maxima"] or filehash(binary)!=prior["arm64"] or
        filehash(RUNS/"native-parity/development/config.json")!=parity["config"]):
        raise ValueError("time only the parity-tested binary")
    groups,donors,by=sample("development",cfg["sample_episodes"])
    batch=[]
    for i,g in enumerate(groups):
        r=conditions(g)[0]
        seq=frames(Timeline(g,r),by[i,r,"benefit"]["path"])
        batch.append((bytes.fromhex(donors[i]["packet"]),seq))
    ticks=[]
    with Bridge(binary) as host:
        for i in range(cfg["warmup_episodes"]):
            host.bench(*batch[i],i)
        for rep in range(cfg["latency_repetitions"]):
            for i,(wire,obs) in enumerate(batch):
                ticks.append(host.bench(wire,obs,i+rep))
        freq=host.freq
        sizes=host.sizes
    raw=np.concatenate(ticks)
    buf=io.BytesIO()
    np.savez_compressed(buf,ticks=raw)
    samples=atomic(REPORTS/"latency-arm64-ticks.npz",buf.getvalue())
    def quant(x):
        return dict(median_us=float(np.median(x)),p95_us=float(np.quantile(x,.95)))
    times=raw.astype(float)*(1.e6/freq)
    result=dict(methods={m:quant(times[:,i]) for i,m in enumerate(("core28","mapper","benefit"))},
        diff_vs_core=quant(times[:,2]-times[:,0]),diff_vs_mapper=quant(times[:,2]-times[:,1]),
        clock="QueryPerformanceCounter in native ARM64 process",ticks_per_second=freq,
        samples_per_method=len(raw),episodes=len(batch),warmup=cfg["warmup_episodes"],
        repeats=cfg["latency_repetitions"],raw=filehash(samples),tested_exe=filehash(binary),
        footprint=footprint(read(REPORTS/"build-arm64.json"),sizes),
        method="Rotate three methods within each factual tick. Identical observation and command prefix. "
               "Clock surrounds px_step, excluding setup, model expansion, I/O and scoring.")
    out=dump(REPORTS/"native-arm64.json",result)
    mark("python -m parallax.device_timing",start,[samples,out,REPORTS/"build-arm64.json"],
        "python -m unittest discover -s tests -v","Windows ARM64 verification is local to this host.")
    print(result,flush=True)


if __name__=="__main__":
    measure()
