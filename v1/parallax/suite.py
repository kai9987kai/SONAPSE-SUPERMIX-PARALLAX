"""Batched factual trials, with exact configuration and completion digests."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import time
import traceback
from .io import (ROOT, RUNS, SCHEMA, MANIFEST, APEX, CORE, atomic, dump, read, digest,
                 filehash, canonical, timestamp, environment, space, mark, verify)
from .jobs import engine,program,commit,valid,verified,unpack


def kernel(models):
    return {**engine(bool(models)),**program([ROOT/"parallax"/n for n in
            ("paired.py","suite.py","trial.py")])}


def batch(args):
    from .trial import trial
    from .runner import compare
    from .worlds import load_target, Timeline, conditions
    dst,key,i,groups,donors,methods,fallback,models,ref=args
    if valid(dst,i,key):
        return
    t0=time.monotonic()
    cpu=time.process_time()
    started=timestamp()
    data=[]
    try:
        for g in groups:
            base=load_target(g)
            d=donors[g["id"]]
            for r in conditions(g):
                tl=Timeline(g,r,base)
                cell={m:trial(tl,d,m,fallback,models) for m in methods}
                local=cell[fallback] if fallback in cell else ref[g["id"],r]
                for m,row in cell.items():
                    partner=cell.get({"I2":"I1","D2":"D1"}.get(m))
                    compare(row,local,partner)
                    data.append(canonical(row)+b"\n")
        packed=gzip.compress(b"".join(data),compresslevel=5,mtime=0)
        atomic(dst/f"{i:05d}.jsonl.gz",packed)
        dump(dst/f"{i:05d}.ok",dict(key=key,index=i,first=groups[0]["id"],last=groups[-1]["id"],
             sha256=digest(packed),size=len(packed),count=len(data),start=started,end=timestamp(),
             seconds=time.monotonic()-t0,cpu=time.process_time()-cpu))
    except Exception as e:
        dump(dst/f"{i:05d}.{time.time_ns()}.failure.json",dict(key=key,group=g["id"],
             exception=str(e),trace=traceback.format_exc(),when=timestamp()))
        raise


def run(profile,name,groups,donors,methods,workers,local,models=None,lock=None,shard=16):
    if profile!="development" and not lock:
        raise ValueError("unsealed evaluation")
    if len(set(methods))!=len(methods):
        raise ValueError("duplicate arm")
    space(True)
    models=models or {}
    folder=RUNS/profile
    dest=folder/name
    local_rows={}
    ref_hash=None
    if local not in methods:
        if profile!="development":
            raise ValueError("missing matched fallback")
        local_rows={(r["g"],r["r"]):r for r in verified(folder/"local") if r["m"]==local}
        ref_hash=digest(canonical(list(local_rows.values())))
    n=(len(groups)+shard-1)//shard
    config=dict(schema=SCHEMA,profile=profile,stage=name,engine=kernel(models),
      models={"sender":APEX,"receiver":CORE,"others":digest(canonical(models))},
      pilot=MANIFEST,groups=digest(canonical(groups)),donors=digest(canonical(donors)),
      methods=list(methods),fallback=local,shard_size=shard,shards=n,extra=True,
      lock=lock,environment=environment(),local_reference=ref_hash)
    key=commit(dest,config)
    work=[]
    for i in range(n):
        if valid(dest,i,key):
            continue
        sub=groups[i*shard:(i+1)*shard]
        sources={g["id"]:donors[g["id"]] for g in sub}
        ref={k:r for k,r in local_rows.items() if k[0] in sources}
        work.append((dest,key,i,sub,sources,methods,local,models,ref))
    if not work and (dest/"complete.json").exists():
        previous=read(dest/"complete.json")
        if previous["key"]!=key or previous["shards"]!=[filehash(dest/f"{i:05d}.ok") for i in range(n)]:
            raise ValueError("bad seal")
        return previous
    started=timestamp()
    t0=time.monotonic()
    print(profile,name,"pending shards",len(work),"of",n,flush=True)
    pool=ProcessPoolExecutor(max_workers=workers) if workers>1 else None
    try:
        done=pool.map(batch,work) if pool else map(batch,work)
        for j,_ in enumerate(done,1):
            space()
            if j%max(1,n//12)==0 or j==len(work):
                print(name,n-len(work)+j,"/",n,round(time.monotonic()-t0,2),"s",flush=True)
    finally:
        if pool:
            pool.shutdown(cancel_futures=True)
    if not all(valid(dest,i,key) for i in range(n)):
        raise ValueError("incomplete execution")
    marks=[read(dest/f"{i:05d}.ok") for i in range(n)]
    info=dict(schema=SCHEMA,key=key,workers_last=workers,shards=[filehash(dest/f"{i:05d}.ok")
        for i in range(n)],count=sum(m["count"] for m in marks),bytes=sum(m["size"] for m in marks),
        cpu_s=sum(m["cpu"] for m in marks),worker_s=sum(m["seconds"] for m in marks),
        start=min(m["start"] for m in marks),last_start=started,end=timestamp(),
        last_wall_s=time.monotonic()-t0,exceptions=[p.name for p in dest.glob("*.failure.json")])
    dump(dest/"complete.json",info)
    return info


def mechanism(workers=1):
    from .partition import records
    from .controls import FACTORIAL, TIMING, NEGATIVE, RULES
    from .paired import MAP_CONTROLS
    verify()
    start=time.monotonic()
    f=RUNS/"development"
    groups=records("development")
    donors=read(f/"donors.json")
    local=read(f/"fallback.json")["L"]
    files=[]
    for stage,methods in (("history",FACTORIAL),("choices",TIMING+NEGATIVE+RULES+MAP_CONTROLS)):
        run("development",stage,groups,donors,methods,workers,local)
        files.append(f/stage/"complete.json")
    mark(f"python -m parallax mechanism --workers {workers}",start,files,
         "python -m parallax analyse --profile development",
         "Check recovery from GRU state against the original mapper fallback control.")
