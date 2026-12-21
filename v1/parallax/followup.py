"""Small, independently versioned supplementary cohorts. No changes to the test pipeline."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import time
import traceback

from .io import (ROOT,RUNS,REPORTS,SCHEMA,read,dump,canonical,filehash,digest,atomic,mark,
                 environment,verify,space,timestamp)
from .jobs import commit,valid,verified,program
from .protocol import verify_lock


def prerequisites():
    verify()
    lock=verify_lock()["digest"]
    seal={}
    for name in ("confirm","replication"):
        for suffix in ("audit","results"):
            path=REPORTS/f"{name}-{suffix}.json"
            if not path.exists() or read(path)["lock"]!=lock:
                raise ValueError("finish both locked profiles before supplementary work")
            seal[path.name]=filehash(path)
    return lock,seal


def batch(args):
    root,index,key,fn,subset=args
    t0=time.monotonic()
    t1=time.process_time()
    started=timestamp()
    try:
        space()
        raw=[canonical(r)+b"\n" for g in subset for r in fn(g)]
        payload=gzip.compress(b"".join(raw),compresslevel=6,mtime=0)
        atomic(root/f"{index:05d}.jsonl.gz",payload)
        dump(root/f"{index:05d}.ok",dict(index=index,key=key,start=started,end=timestamp(),
             seconds=time.monotonic()-t0,cpu=time.process_time()-t1,
             size=len(payload),count=len(raw),sha256=digest(payload)))
    except Exception as e:
        dump(root/f"{index:05d}.{time.time_ns()}.failure.json",dict(index=index,key=key,
             exception=str(e),trace=traceback.format_exc(),when=timestamp()))
        raise


def execute(name,parameters,items,fn,extra_sources,workers=2,shard=12):
    lock,seal=prerequisites()
    space(True)
    if not 1<=workers<=3 or not items:
        raise ValueError("invalid worker count or cohort")
    root=RUNS/"supplement"/name
    n=(len(items)+shard-1)//shard
    inputs=[ROOT/"parallax"/"followup.py",*extra_sources]
    config=dict(schema=SCHEMA,profile=name,stage="supplement",inputs=program(inputs),
        lock=lock,parents=seal,parameters=parameters,shards=n,shard_size=shard,
        groups=digest(canonical(items)),environment=environment())
    key=commit(root,config)
    jobs=[(root,i,key,fn,items[i*shard:(i+1)*shard]) for i in range(n) if not valid(root,i,key)]
    done=root/"complete.json"
    if done.exists():
        old=read(done)
        if jobs or old["key"]!=key or old["shards"]!=[filehash(root/f"{i:05d}.ok") for i in range(n)]:
            raise ValueError("supplement changed after seal")
        return root
    t0=time.monotonic()
    print(name,"pending",len(jobs),"of",n,"shards",flush=True)
    if workers>1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i,_ in enumerate(pool.map(batch,jobs),1):
                if i%max(1,n//10)==0:
                    print(name,"completed",n-len(jobs)+i,"of",n,flush=True)
                space()
    else:
        for args in jobs:
            batch(args)
    checks=[]
    for i in range(n):
        if not valid(root,i,key):
            raise ValueError("incomplete diagnostic")
        checks.append(read(root/f"{i:05d}.ok"))
    failures=sorted(p.name for p in root.glob("*.failure.json"))
    if failures:
        raise ValueError("inspect failed shards "+str(failures))
    dump(done,dict(schema=SCHEMA,key=key,workers_last=workers,
        shards=[filehash(root/f"{i:05d}.ok") for i in range(n)],
        count=sum(m["count"] for m in checks),bytes=sum(m["size"] for m in checks),
        worker_s=sum(m["seconds"] for m in checks),cpu_s=sum(m["cpu"] for m in checks),
        start=min(m["start"] for m in checks),end=timestamp(),last_wall_s=time.monotonic()-t0,
        exceptions=failures))
    return root
