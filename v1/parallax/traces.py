"""Receipt-checked regeneration. Controller inputs and evaluator truth have separate files."""
from __future__ import annotations
from collections import defaultdict
import gzip
import json
import time

import numpy as np

from .audit import read_rows
from .controls import LOCAL, REFERENCES
from .io import (ROOT, RUNS, REPORTS, verify, filehash, read, canonical, digest, mark,
                 dump, atomic, space)
from .jobs import valid, unpack
from .learning import decode_artifact
from .packet import parse
from .partition import records
from .runner import deploy, compare, divergence
from .trial import trial
from .worlds import Timeline, conditions, fault, load_target

PROFILES=("development","confirm","replication")
IDS=("mapper","benefit")


def source(profile):
    if profile not in PROFILES:
        raise ValueError("unknown cohort")
    verify()
    result=REPORTS/(profile+("-results.json" if profile!="development" else ".json"))
    if not result.exists():
        raise ValueError("finish the independent audit and report first")
    audit=read(REPORTS/f"{profile}-audit.json")
    if audit["engineering_exceptions"]:
        raise ValueError("unresolved audit")
    if profile!="development":
        from .protocol import verify_coverage
        cfg,n=verify_coverage(profile)
        if audit["lock"]!=cfg["digest"] or n!=audit["episodes"] or read(result)["lock"]!=cfg["digest"]:
            raise ValueError("wrong report")
        if any(filehash(RUNS/profile/k/"complete.json")!=v for k,v in audit["stage_hashes"].items()):
            raise ValueError("stage changed")
    return result


def read_case(profile,gid,regime,method):
    """Check the original seal and shard, including bootstrap data dependencies."""
    folder=RUNS/profile
    result={}
    for stage in (("local","history","choices","learned") if profile=="development" else ("locked",)):
        root=folder/stage
        header=read(root/"complete.json")
        cfg=read(root/"config.json")
        j=gid//cfg["shard_size"]
        key=digest(canonical(cfg))
        if (key!=header["key"] or not valid(root,j,key) or
             filehash(root/f"{j:05d}.ok")!=header["shards"][j]):
            raise ValueError("invalid evidence")
        for x in unpack(root/f"{j:05d}.jsonl.gz"):
            if x["g"]==gid and x["r"]==regime:
                result[x["m"]]=x
    if method not in result:
        raise ValueError("unknown method or condition")
    return result


def write_trace(root,label,legal,audit):
    out={}
    for suffix,obj in (("agent",legal),("audit",audit)):
        data=canonical(obj)
        payload=gzip.compress(data,compresslevel=7,mtime=0)
        dest=root/f"{label}.{suffix}.json.gz"
        if dest.exists() and gzip.decompress(dest.read_bytes())!=data:
            raise ValueError("regenerated trace changed "+str(dest))
        if not dest.exists():
            atomic(dest,payload)
        out[dest.name]=filehash(dest)
    return out


def models():
    return {f.stem:decode_artifact(f.read_bytes()) for f in (ROOT/"models").glob("*.px")}


def reproduce(g,d,regime,method,expected,artifacts,root):
    tl=Timeline(g,regime)
    row,legal,audit=trial(tl,d,method,models=artifacts,trace=True)
    initial=g["split"] in ("train","validation") and method in (*LOCAL,*REFERENCES)
    compare(row,expected["ES" if initial else "mapper"],
            expected.get({"I2":"I1","D2":"D1"}.get(method)))
    stored=expected[method]
    # The earlier development local screen used ES as its reference. Its later
    # matched contrasts use the selected mapper. Never silently transfer a label.
    different=[k for k in stored if stored[k]!=row.get(k)]
    if different:
        raise ValueError(f"replay mismatch {g['id']} {regime} {method} {different}")
    label=f"{g['id']:05d}-{regime}-{method}"
    w=tl.base
    truth=dict(group=g,record=stored,regime=regime,resources=sorted(w.res0),start=w.start,
               walls=w.walls.astype(int).tolist(),door=tl.door,
               mask_before=fault(g,regime),mask_after=fault(g,regime,8),ticks=audit)
    # No layout, seed, regime, donor result, physical displacement or true mask in the agent log.
    public=dict(packet=row["packet"],ticks=legal)
    files=write_trace(root,label,public,truth)
    return files,(row,legal,audit)


def replay(profile,gid,regime,method):
    start=time.monotonic()
    source(profile)
    groups=records(profile)
    if gid<0 or gid>=len(groups) or regime not in conditions(groups[gid]):
        raise ValueError("no such group and regime")
    d=read(RUNS/profile/"donors.json")[gid]
    rows=read_case(profile,gid,regime,method)
    folder=RUNS/"traces"/profile
    out,(row,_,_)=reproduce(groups[gid],d,regime,method,rows,models(),folder)
    mark(f"python -m parallax trace --profile {profile} --group {gid} --regime {regime} "
         f"--method {method}",start,[folder/k for k in out],"python -m parallax studio")
    print(row)
    print(*[folder/k for k in out],sep="\n")


def select(profile,groups):
    """Earliest failure per method × stratum, plus labelled examples with divergent paths."""
    first={}
    saved=defaultdict(dict)
    for x in read_rows(profile,["local","choices"] if profile=="development" else ["locked"]):
        m=x["m"]
        r=x["r"]
        i=x["g"]
        if profile=="development" and groups[i]["split"]!="validation":
            continue
        if m in IDS:
            saved[i,r][m]={k:x[k] for k in ("path","win","probes","first","hits","reject","branch_diff",
                                             "agree_blocked")}
        if not x["win"]:
            first.setdefault((r,m),i)
    examples={}
    scores={}
    collisions=[]
    for (i,r),cell in sorted(saved.items()):
        a,b=cell["benefit"],cell["mapper"]
        first_diff=divergence(a["path"],b["path"])
        mode={1:"rescue",0:"tie",-1:"loss"}[a["win"]-b["win"]]
        if r=="structured" and mode=="loss" and a["agree_blocked"]>0:
            collisions.append((a["hits"]-b["hits"],a["agree_blocked"],-i))
        # Prefer an early visible decision. Each example is illustrative, never a denominator.
        rank=(int(first_diff>=0),int(a["branch_diff"]==first_diff>=0),int(a["probes"]>0),
              int(a["reject"]>0),int(a["first"]>=0),-i)
        key=r,mode
        if key not in scores or rank>scores[key]:
            scores[key]=rank
            examples[key]=i
    if collisions:
        i=-max(collisions)[-1]
        if examples["structured","loss"]!=i:
            examples["structured","blocked_agreement"]=i
    return first,examples


def path_preview(row,ticks):
    return dict(win=row["win"],picks=row["pickups"],hits=row["hits"],steps=row["steps"],
                path=row["path"],positions=[t["pos"] for t in ticks]+[ticks[-1]["next"]],
                collected=[0]+[t["collected"] for t in ticks])


def compact(g,d,regime,full):
    w=load_target(g)
    b,_,ba=full["mapper"]
    a,legal,aa=full["benefit"]
    hint,_=parse(bytes.fromhex(a["packet"]))
    log=[]
    for l in legal:
        x=np.frombuffer(bytes.fromhex(l["obs"]),"<f4")
        log.append(dict(raw="".join("?" if v<0 else str(int(v)) for v in x[:25]),
            resources=l["resources"],local=l["local_gru"],donor=l["donor"],fallback=l["fallback"],
            cmd=l["cmd"],why=l["why"],probe=l["probe"],remaining=l["remaining"],
            active=l["active"],reject=l["reject"],revoked=l["revoked"],calls=l["calls"],
            axes=l["axes"],known=l["known"].bit_count(),mask=l["mask"],evidence=l["diagnosis"],
            choices=[[v["probability"],v["relevant"],v["gain"],v["cost"]]
                   for v in (l["choices"] or [])]))
    return dict(id=g["id"],regime=regime,label={1:"rescue",0:"tie",-1:"loss"}[a["win"]-b["win"]],
        packet=a["packet"],hint=hint,donorWin=d["win"],door=g["door"] if regime=="scene" else None,
        family=g["family"],topology=g["topology"],first=a["first_L"],use=a["first"],
        reject=a["reject"],solved=a["found"],branch=a["branch_diff"],probes=a["probes"],
        walls=["".join(map(str,line)) for line in w.walls.astype(int).tolist()],
        resources=sorted(w.res0),truth=fault(g,regime),after=fault(g,regime,8),
        local=path_preview(b,ba),advice=path_preview(a,aa),ticks=log)


def regenerate(profile):
    result=source(profile)
    groups=records(profile)
    donors=read(RUNS/profile/"donors.json")
    folder=RUNS/"traces"/profile
    first,examples=select(profile,groups)
    targets=defaultdict(set)
    for (r,m),i in first.items():
        targets[i,r].add(m)
    for (r,label),i in examples.items():
        targets[i,r].update(IDS)
    # Also save the first candidate failures with their matched local counterfactual.
    for (r,m),i in first.items():
        if m=="benefit":
            targets[i,r].update(IDS)
    artifacts=models()
    archive={}
    cases=[]
    used=set()
    for (i,r),methods in sorted(targets.items()):
        rows=read_case(profile,i,r,sorted(methods)[0])
        full={}
        for method in sorted(methods):
            files,full[method]=reproduce(groups[i],donors[i],r,method,rows,artifacts,folder)
            archive.update(files)
        if i not in used:
            used.add(i)
            sender,log=deploy(groups[i],True)
            if any(donors[i][k]!=v for k,v in sender.items()):
                raise ValueError("sender trace mismatch")
            archive.update(write_trace(folder,f"{i:05d}-sender",dict(ticks=log),
                                        dict(group=groups[i],outcome=sender)))
        if (i,r) in {(idx,reg) for (reg,_),idx in examples.items()}:
            c=compact(groups[i],donors[i],r,full)
            c["collisionExample"]=r=="structured" and i==examples.get((r,"blocked_agreement"))
            cases.append(c)
    if not {"rescue","tie","loss"}<={c["label"] for c in cases}:
        raise ValueError("insufficient examples, do not fabricate")
    path=dump(folder/"index.json",dict(profile=profile,report=filehash(result),files=archive,
         failures=[dict(regime=r,method=m,group=i) for (r,m),i in sorted(first.items())],
         examples=[dict(regime=r,label="loss" if label=="blocked_agreement" else label,group=i,
                        selection=label) for (r,label),i in sorted(examples.items())],
         note="Examples prefer a divergent tick, visible branch disagreement and diagnostic movement. "
              "Break remaining ties by post-move rejection, use, then earliest group. An additional "
              "illustrative structured loss maximizes excess collisions among cases with a blocked "
              "agreement. Break ties by blocked agreements, then earliest group."))
    return path,cases
