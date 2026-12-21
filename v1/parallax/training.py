"""Development-only simulator forks. No training observations enter a test policy."""
from __future__ import annotations
from collections import defaultdict, Counter
import copy
import gzip
import time

from .io import ROOT, RUNS, REPORTS, atomic, dump, read, mark, canonical, filehash, digest
from .jobs import verified, unpack
from .partition import records
from .paired import controller
from .runner import Guard
from .worlds import PRIMARY, Timeline, conditions, load_target
from .selector import FEATURES
from .suite import run

DEV=RUNS/"development"
FORKS=DEV/"forks"
SEEDS=(167,271,379,487,593)


def allowed(g):
    if g["split"]!="train" or not g["cluster"].startswith("development/"):
        raise ValueError("simulator labels are development-training only")


def fork(tl,d,rule,fallback):
    """Snapshot after the observation, before any physical move or probe debit."""
    allowed(tl.g)
    p=controller(rule,fallback)
    p.reset(bytes.fromhex(d["packet"]))
    w=tl.reset()
    pending=None
    while not w.done and w.t<8:
        obs,pending=tl.view(w,pending)
        prior,repeats,budget=p.last,p.repeats,p.probes
        selected=p.step(obs)
        if p.feat is None:
            w.step(selected)
            continue
        la,da=p.log["local"],p.log["donor"]
        if la==da or budget>=2 or len(p.feat)!=4:
            raise ValueError("ineligible fork")
        # Deduplicate commands. Taking a task proposal as such costs no diagnostic.
        # The rule's own scheduled check is also rolled with its actual debit if different.
        trials=[(a,a not in (la,da)) for a in range(4)]
        original=(selected,p.log["probe"])
        if original not in trials:
            trials.append(original)
        outcomes=[]
        for a,diagnostic in trials:
            env,agent,prev=copy.deepcopy((w,p,pending))
            agent.last=a
            agent.repeats=repeats+1 if prior==a else 1
            agent.probes=budget+int(diagnostic)
            agent.log.update(cmd=a,probe=diagnostic,remaining=2-agent.probes)
            guard=Guard()
            guard.probes=budget
            guard.step(w.t,a,agent.log,0)
            env.step(a)
            calls=agent.calls
            while not env.done:
                obs,prev=tl.view(env,prev)
                before=agent.calls
                act=agent.step(obs)
                guard.step(env.t,act,agent.log,agent.calls-before)
                env.step(act)
            outcomes.append(dict(action=a,probe=diagnostic,win=int(env.success),steps=env.t,
                               probes=agent.probes,continuation_calls=agent.calls-calls))
        local_win=outcomes[la]["win"]
        return dict(g=tl.g["id"],cluster=tl.g["cluster"],r=tl.regime,t=w.t,local=la,
                donor=da,rule_cmd=selected,rule_diagnostic=original[1],rule_i=trials.index(original),
                x=p.feat,y=[o["win"]-local_win for o in outcomes[:4]],outcomes=outcomes,
                prefix_calls=p.calls)
    return None


def headroom():
    start=time.monotonic()
    choice=read(REPORTS/"before-training.json")
    groups=records("development")
    donors=read(DEV/"donors.json")
    rule=choice["rule"]
    actual={(r["g"],r["r"]):r for r in verified(DEV/"choices") if r["m"]==rule}
    root=FORKS
    root.mkdir(exist_ok=True,parents=True)
    config=dict(rule=rule,fallback=choice["L"],features=list(FEATURES),seeds=list(SEEDS),
                parent=filehash(DEV/"choices"/"complete.json"),generation=filehash(__file__),
                selection=filehash(REPORTS/"before-training.json"))
    if (root/"config.json").exists():
        if read(root/"config.json")!=config:
            raise ValueError("training design drift")
    else:
        dump(root/"config.json",config)
    counters=defaultdict(Counter)
    frames=[]
    train=[g for g in groups if g["split"]=="train"]
    receipts=[]
    for i in range(0,len(train),16):
        path=root/f"{i:04d}.jsonl.gz"
        mark_path=path.with_suffix(".ok")
        subset=train[i:i+16]
        if mark_path.exists():
            if filehash(path)!=read(mark_path)["sha256"]:
                raise ValueError("fork corruption")
            results=list(unpack(path))
        else:
            results=[]
            for g in subset:
                w=load_target(g)
                for r in conditions(g,False):
                    if r not in PRIMARY:
                        continue
                    label=fork(Timeline(g,r,w),donors[g["id"]],rule,choice["L"])
                    results.append(dict(g=g["id"],r=r,sample=label))
            atomic(path,gzip.compress(b"".join(canonical(o)+b"\n" for o in results),mtime=0))
            dump(mark_path,dict(sha256=filehash(path),count=len(results),design=digest(canonical(config))))
        receipts.append(filehash(path))
        for row in results:
            g,r,z=row["g"],row["r"],row["sample"]
            allowed(groups[g])
            c=counters[r]
            c["n"]+=1
            if z is None:
                continue
            original=z["outcomes"][z["rule_i"]]
            if any(original[k]!=actual[g,r][k] for k in ("win","steps","probes")):
                raise ValueError("fork restoration mismatch")
            c["forks"]+=1
            c["calls"]+=z["prefix_calls"]+sum(o["continuation_calls"] for o in z["outcomes"])
            c["possible_rescue"]+=int(not original["win"] and any(o["win"] for o in z["outcomes"][:4]))
            c["possible_loss"]+=int(original["win"] and any(not o["win"] for o in z["outcomes"][:4]))
            c["positive_labels"]+=z["y"].count(1)
            c["negative_labels"]+=z["y"].count(-1)
            frames.append(z)
    target=100*sum(counters[r]["possible_rescue"]/counters[r]["n"] for r in PRIMARY)/4
    info=dict(training_groups=len(train),sampled=len(frames),training_actions=4*len(frames),
              stats=counters,possible_rescue_pp=target,train=bool(target>=2),threshold_pp=2,
              rule=rule,shards=receipts,seconds=time.monotonic()-start)
    dump(REPORTS/"headroom.json",info)
    mark("python -m parallax headroom",start,[REPORTS/"headroom.json",root/"config.json"],
         "python -m parallax train --workers 3" if info["train"] else "python -m parallax power",
         "Oracle headroom is training-only, conditional on one sampled choice and a fixed continuation.")
    print({k:v for k,v in info.items() if k!="shards"})
    return info,frames


def train(workers):
    from .learning import fit,export_artifact,decode_artifact
    start=time.monotonic()
    info,frames=headroom()
    if not info["train"]:
        print("Below the training threshold.")
        return
    groups=records("development")
    for z in frames:
        allowed(groups[z["g"]])
    models=fit(frames,SEEDS)
    files=[]
    sizes={}
    for name,m in models.items():
        raw=export_artifact(m)
        dest=ROOT/"models"/(name+".px")
        if dest.exists() and dest.read_bytes()!=raw:
            raise ValueError("refusing to replace a trained model")
        atomic(dest,raw)
        restored=decode_artifact(raw)
        if restored!=m or len(raw)>1024:
            raise ValueError("failed quantised export")
        models[name]=restored
        sizes[name]=dict(bytes=len(raw),sha256=filehash(dest))
        files.append(dest)
    meta=dict(seeds=list(SEEDS),features=list(FEATURES),sizes=sizes,fit_groups=len(set(
          z["cluster"] for z in frames)),training_samples=len(frames)*4,
          fit_seconds=time.monotonic()-start,source_hash=filehash(ROOT/"parallax"/"learning.py"))
    files.append(dump(REPORTS/"training.json",meta))
    run("development","learned",groups,read(DEV/"donors.json"),list(models),workers,
        read(DEV/"fallback.json")["L"],models=models)
    files.append(DEV/"learned"/"complete.json")
    mark(f"python -m parallax train --workers {workers}",start,files,
         "python -m parallax analyse --profile development","Select only on validation, aggregate all five fits.")
