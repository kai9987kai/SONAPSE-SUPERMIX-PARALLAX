"""Atomic independent shards. No outcome enters the progress stream."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import os
import sys
import time
import traceback
from pathlib import Path
from .io import (ROOT, RUNS, PILOT, SCHEMA, MANIFEST, APEX, CORE, atomic, dump, read,
                 digest, filehash, canonical, environment, timestamp, space)


def program(files):
    return {str(f.relative_to(ROOT).as_posix()):filehash(f) for f in sorted(files)}


def engine(extra=False):
    names=["__init__","io","packet","adapters","evidence","worlds","partition","memory",
           "selector","controls","runner","jobs"]
    if extra:
        names+=["learning"]
    src=program([ROOT/"parallax"/(n+".py") for n in names]+list((ROOT/"upstream").rglob("subset.json")))
    return src


def commit(folder,config):
    key=digest(canonical(config))
    path=folder/"config.json"
    if path.exists():
        if read(path)!=config:
            raise ValueError(f"configuration mismatch in {folder.name}, refusing mixed resume")
    else:
        if folder.exists() and any(folder.glob("*.ok")):
            raise ValueError("orphaned records")
        dump(path,config)
    return key


def unpack(path):
    with gzip.open(path,"rt",encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def valid(folder,idx,key):
    marker=folder/f"{idx:05d}.ok"
    if not marker.exists():
        return False
    info=read(marker)
    data=folder/f"{idx:05d}.jsonl.gz"
    if (info["key"]!=key or info["index"]!=idx or filehash(data)!=info["sha256"]):
        raise ValueError(f"bad shard {folder.name} / {idx}")
    return True


def verified(folder):
    cfg=read(folder/"config.json")
    key=digest(canonical(cfg))
    index=read(folder/"complete.json")
    if index["key"]!=key or len(index["shards"])!=cfg["shards"]:
        raise ValueError("stage identity mismatch")
    count=0
    for i,sha in enumerate(index["shards"]):
        if filehash(folder/f"{i:05d}.ok")!=sha or not valid(folder,i,key):
            raise ValueError("damaged shard")
        for row in unpack(folder/f"{i:05d}.jsonl.gz"):
            count+=1
            yield row
    if count!=index["count"]:
        raise ValueError("coverage mismatch")


def run_shard(args):
    from .runner import deploy, episode, compare
    from .worlds import load_target, Timeline, conditions
    dest,key,i,groups,sources,methods,fallback,models,stage,extra=args
    if valid(dest,i,key):
        return i
    start=time.monotonic()
    cpu=time.process_time()
    t0=timestamp()
    rows=[]
    try:
        for g in groups:
            if stage=="sender":
                rows.append(deploy(g))
                continue
            base=load_target(g)
            donor=sources[g["id"]]
            for regime in conditions(g,extra):
                timeline=Timeline(g,regime,base)
                case={}
                for m in methods:
                    case[m]=episode(timeline,donor,m,fallback,models.get(m))
                if fallback in case:
                    for name,r in case.items():
                        partner=case.get({"I2":"I1","D2":"D1"}.get(name))
                        compare(r,case[fallback],partner)
                rows.extend(case.values())
        data=gzip.compress(b"".join(canonical(r)+b"\n" for r in rows),compresslevel=5,mtime=0)
        atomic(dest/f"{i:05d}.jsonl.gz",data)
        info=dict(key=key,index=i,first=groups[0]["id"],last=groups[-1]["id"],
                  sha256=digest(data),size=len(data),count=len(rows),
                  start=t0,end=timestamp(),seconds=time.monotonic()-start,cpu=time.process_time()-cpu)
        dump(dest/f"{i:05d}.ok",info)
        return i
    except Exception as ex:
        dump(dest/f"{i:05d}.{time.time_ns()}.failure.json",dict(key=key,when=timestamp(),
             group=g["id"],exception=str(ex),trace=traceback.format_exc()))
        raise


def stage(profile,stage_name,groups,methods=(),donors=None,fallback="ES",workers=1,models=None,
          shard=16,extra=True,lock=None,root=RUNS,interrupt_after=None):
    """Interrupt injection is restricted to unsealed test workspaces."""
    if interrupt_after is not None and (root==RUNS or lock is not None):
        raise ValueError("test-only interruption")
    if profile=="confirm" and not lock:
        raise ValueError("locked execution requires a verified freeze")
    space(True)
    started=timestamp()
    t0=time.monotonic()
    dest=root/profile/stage_name
    models=models or {}
    count=(len(groups)+shard-1)//shard
    config=dict(schema=SCHEMA,profile=profile,stage=stage_name,engine=engine(bool(models)),
         models={"sender":APEX,"receiver":CORE,"others":digest(canonical(models))},
         pilot=MANIFEST,groups=digest(canonical(groups)),donors=digest(canonical(donors)),
         methods=list(methods),fallback=fallback,shard_size=shard,shards=count,
         extra=extra,lock=lock,environment=environment())
    key=commit(dest,config)
    work=[]
    for i in range(count):
        if valid(dest,i,key):
            continue
        subset=groups[i*shard:(i+1)*shard]
        sources={g["id"]:donors[g["id"]] for g in subset} if donors is not None else {}
        work.append((dest,key,i,subset,sources,methods,fallback,models,stage_name,extra))
    if not work and (dest/"complete.json").exists():
        old=read(dest/"complete.json")
        if old["key"]!=key or old["shards"]!=[filehash(dest/f"{i:05d}.ok") for i in range(count)]:
            raise ValueError("invalid completion record")
        return old
    print(profile,stage_name,"shards",count-len(work),"/",count,"workers",workers,flush=True)
    pool=ProcessPoolExecutor(max_workers=workers) if workers>1 else None
    try:
        done=pool.map(run_shard,work) if pool else map(run_shard,work)
        for n,i in enumerate(done,1):
            if not valid(dest,i,key):
                raise RuntimeError("missing completion marker")
            space()
            if n%max(1,count//10)==0 or n==len(work):
                print(profile,stage_name,count-len(work)+n,"/",count,round(time.monotonic()-t0,1),"s",flush=True)
            if interrupt_after==n:
                raise InterruptedError("fixture stop")
    finally:
        if pool:
            pool.shutdown(cancel_futures=True)
    marks=[read(dest/f"{i:05d}.ok") for i in range(count)]
    summary=dict(schema=SCHEMA,key=key,workers_last=workers,shards=[filehash(dest/f"{i:05d}.ok")
       for i in range(count)],count=sum(x["count"] for x in marks),bytes=sum(x["size"] for x in marks),
       cpu_s=sum(x["cpu"] for x in marks),worker_s=sum(x["seconds"] for x in marks),
       start=min(x["start"] for x in marks),last_start=started,end=timestamp(),
       last_wall_s=time.monotonic()-t0,exceptions=[f.name for f in dest.glob("*.failure.json")])
    dump(dest/"complete.json",summary)
    return summary


def senders(profile,groups,seed,workers=1,lock=None):
    from .runner import assign
    stage(profile,"sender",groups,workers=workers,lock=lock)
    folder=RUNS/profile
    donors=list(verified(folder/"sender"))
    if [r["g"] for r in donors]!=list(range(len(groups))):
        raise ValueError("sender coverage")
    assign(groups,donors,seed)
    path=folder/"donors.json"
    if path.exists():
        if read(path)!=donors:
            raise ValueError("donor ledger drift")
    else:
        dump(path,donors)
    return donors
