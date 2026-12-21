"""Scoring boundary. Reads raw episodes and maps, never imports the receiver or selector."""
from __future__ import annotations
import csv
from collections import defaultdict, Counter
import itertools
from pathlib import Path
import sys
import time
import numpy as np

from .io import RUNS, ROOT, CORE, REPORTS, dump, read, verify, filehash, canonical, digest
from .jobs import verified
from .partition import retire, disjoint, fixtures, records
from .worlds import (generate, load_target, target_hash, source_hash, conditions, fault,
                     valid_layout, event, PRIMARY)
from .packet import decode, encode, ABSENT, unpack_transcript

DIRECTIONS={"N":(-1,0),"S":(1,0),"W":(0,-1),"E":(0,1)}
METRICS=("steps","hits","probes","passive","overrides","blocked_probes","calls",
         "first_calls","second_calls","recomputed","bytes","used","agree","agree_blocked","conflicts")


def validate_row(row,g,d):
    if row["checkpoint"]!=CORE[:16] or row["D"]!=d["win"] or row["g"]!=g["id"]:
        raise ValueError("invalid checkpoint or sender linkage")
    if row["win"] not in (0,1) or row["win"]!=int(row["pickups"]==5):
        raise ValueError("inconsistent success")
    path=row["path"]
    if (not 1<=len(path)<=60 or len(path)!=row["steps"] or
            any(a not in DIRECTIONS for a in path) or (not row["win"] and len(path)!=60)):
        raise ValueError("trajectory length")
    mask=row["probe_ticks"]
    if (type(mask) is not int or mask<0 or mask>=1<<min(len(path),8)
       or mask.bit_count()!=row["probes"] or row["probes"]>2
       or row["passive"]+row["probes"]!=len(path) or row["blocked_probes"]>row["probes"]):
        raise ValueError("probe budget")
    if not (0<=row["peak_calls"]<=(5 if row["m"]=="replay4" else 2)
          and 0<=row["calls"]<=len(path)*row["peak_calls"]
          and row["first_calls"]+row["second_calls"]+row["recomputed"]==row["calls"]):
        raise ValueError("forward budget")
    if any(type(row[k]) is not int or row[k]<0 for k in METRICS):
        raise ValueError("invalid counter")
    if row["m"]!="replay4" and row["recomputed"]:
        raise ValueError("undeclared replay")
    for name in ("first","reject","disagrees","found","branch_diff"):
        if not -1<=row[name]<len(path):
            raise ValueError("event outside mission")
    msg=bytes.fromhex(row["packet"])
    decode(msg)
    if row["bytes"]==0 and msg!=ABSENT:
        raise ValueError("undeclared message")
    if row["bytes"] not in (0,4,8,11):
        raise ValueError("wire size")
    m=row["m"]
    overrides={"empty":ABSENT.hex(),"constant":encode(0).hex(),"wrong5":encode(d["unrelated"]).hex(),
              "shuffle":d["shuffled_packet"],"transcript":d["short"],"short_mask":d["short"],
              "oracle":encode(fault(g,row["r"])).hex()}
    if row["bytes"] and row["packet"]!=overrides.get(m,d["packet"]):
        raise ValueError("unexpected wire data")


def donor_check(g,d):
    """Independent physics for the original fixed donor path, including all blocked commands."""
    l=generate(g["source"])
    if l.digest!=g["native_source"] or source_hash(l)!=g["source_hash"]:
        raise ValueError("source layout drift")
    pos=l.points[0]
    if not d["path"].startswith("ES") or d["probes"]!=2 or d["g"]!=g["id"]:
        raise ValueError("donor deployment")
    reached=False
    hits=0
    limit=2*(len(l.rows)+len(l.rows[0]))
    obs,commands,motions=unpack_transcript(bytes.fromhex(d["bars"]))
    if commands!=[1,2]:
        raise ValueError("first commands")
    for t,a in enumerate(d["path"]):
        y,x=pos
        if t<3:
            walls=sum((l.rows[(y+i//5-2)%len(l.rows)][(x+i%5-2)%len(l.rows[0])]!=".")<<i
                      for i in range(25))
            if walls^g["mask"]!=obs[t]:
                raise ValueError("corrupt raw transcript")
        dy,dx=DIRECTIONS[a]
        if l.rows[y+dy][x+dx]==".":
            pos=(y+dy,x+dx)
        else:
            hits+=1
        if t<2 and motions[t]!=int((y,x)!=pos):
            raise ValueError("motion flag")
        reached|=pos==l.points[1]
        won=reached and pos==l.points[0]
        if (won or t+1==limit) and t+1!=len(d["path"]):
            raise ValueError("sender terminal overrun")
    if (d["hits"]!=hits or d["win"]!=won or d["steps"]!=len(d["path"])
        or (not won and d["steps"]!=limit) or decode(bytes.fromhex(d["packet"])) not in (None,g["mask"])
        or (d["found"]==-1)!=(d["packet"]==ABSENT.hex())):
        raise ValueError("donor trajectory")


def physics(w,g,r):
    """Re-score a recorded command string without the original simulator's step method."""
    pos=w.start
    res=set(w.res0)
    hits=blocked=0
    door=tuple(g["door"][1:])
    for t,a in enumerate(r["path"]):
        dy,dx=DIRECTIONS[a]
        q=(pos[0]+dy,pos[1]+dx)
        opened=r["r"]=="scene" and t>=g["door"][0] and q==door
        if w.walls[q] and not opened:
            hits+=1
            blocked+=int((r["probe_ticks"]>>t)&1)
        else:
            pos=q
        res.discard(pos)
        if not res and t+1!=r["steps"]:
            raise ValueError("continued after completion")
    if (r["hits"],r["blocked_probes"],r["pickups"],r["win"])!=(hits,blocked,5-len(res),int(not res)):
        raise ValueError("trajectory score mismatch")


def check_cell(rows,expected,local=None):
    names=[x["m"] for x in rows]
    if len(set(names))!=len(names):
        raise ValueError("duplicate method")
    if set(names)!=set(expected):
        raise ValueError("missing or unexpected method")
    keyed={r["m"]:r for r in rows}
    if local in keyed:
        l=keyed[local]
        for r in rows:
            if r["bytes"] and r["m"]!="oracle" and (r["packet"]==ABSENT.hex() or r["reject"]==0):
                if any(r[k]!=l[k] for k in ("path","steps","win","probe_ticks")):
                    raise ValueError("fallback diverged")
            if "first_L" in r:
                first=next((i for i,(a,b) in enumerate(zip(r["path"],l["path"])) if a!=b),-1)
                if first!=r["first_L"]:
                    raise ValueError("wrong first divergence")
    for one,two in (("I1","I2"),("D1","D2")):
        if one in keyed and two in keyed:
            a,b=keyed[one],keyed[two]
            t=a["reject"]
            until=60 if t<0 else t
            if t!=b["reject"] or a["path"][:until]!=b["path"][:until]:
                raise ValueError("pre-revocation discrepancy")
    if "short_mask" in keyed and "transcript" in keyed:
        if keyed["short_mask"]["path"]!=keyed["transcript"]["path"]:
            raise ValueError("unequal three-frame horizon")


def stages(profile):
    if profile in ("smoke","profile"):
        return ["screen"]
    if profile in ("confirm","replication"):
        return ["locked"]
    return [s for s in ("local","factorial","rules","external","history","choices","learned") if
            (RUNS/profile/s/"complete.json").exists()]


def read_rows(profile,stage_list=None):
    for s in stages(profile) if stage_list is None else stage_list:
        for row in verified(RUNS/profile/s):
            if s in ("factorial","rules"):
                row["m"]="mapped_"+row["m"]
            yield row


def independent(profile, recipe=None, publish=True):
    start=time.monotonic()
    verify()
    folder=RUNS/profile
    groups=records(profile)
    fm,used,maps,refs=retire(profile)
    if fixtures(True)!=(fm,set(read(RUNS/"fixtures.json")["layouts"])):
        raise ValueError("pilot exclusions drifted")
    if refs!=read(folder/"groups.json")["prior"]:
        raise ValueError("partition history")
    disjoint(groups,used,maps)
    if [g["id"] for g in groups]!=list(range(len(groups))):
        raise ValueError("missing or duplicated group")
    if recipe and (read(folder/"groups.json")["spec"]!=recipe["spec"] or
                   len(groups)!=recipe["groups"]):
        raise ValueError("unexpected sample")
    donors=read(folder/"donors.json")
    originals=list(verified(folder/"sender"))
    if len(donors)!=len(groups) or len(originals)!=len(groups):
        raise ValueError("missing senders")
    for g,d,base in zip(groups,donors,originals,strict=True):
        if any(d[k]!=v for k,v in base.items()):
            raise ValueError("donor changed")
        if donors[d["shuffled_id"]]["packet"]!=d["shuffled_packet"]:
            raise ValueError("shuffle drift")
        if g["split"]!=groups[d["shuffled_id"]]["split"]:
            raise ValueError("cross-split shuffle")
        donor_check(g,d)
    totals,events={},defaultdict(Counter)
    hashes={}
    accepted=set()
    local_rows={}
    selected_local=read(folder/"fallback.json")["L"] if profile=="development" else None
    names=stages(profile)
    if not names:
        raise ValueError("empty campaign")
    for s in ["sender",*names]:
        cfg=read(folder/s/"config.json")
        hashes[s]=filehash(folder/s/"complete.json")
        if not recipe and s=="sender":
            continue
        if recipe and cfg["lock"]!=recipe["digest"]:
            raise ValueError("unsealed record")
        if s=="sender":
            continue
        methods=cfg["methods"]
        if recipe and methods!=recipe["methods"]:
            raise ValueError("wrong treatment panel")
        prefix="mapped_" if s in ("factorial","rules") else ""
        namespaced=[prefix+m for m in methods]
        if set(namespaced)&accepted:
            raise ValueError("duplicated methods across stages")
        accepted.update(namespaced)
        subset=[g for g in groups if g["split"]=="validation"] if s=="external" else groups
        if digest(canonical(subset))!=cfg["groups"] or digest(canonical(donors))!=cfg["donors"]:
            raise ValueError("group or donor identity mismatch")
        stream=iter(verified(folder/s))
        counter=0
        for g in subset:
            w=load_target(g)
            if not valid_layout(w) or g["door"]!=event(w,g["event"]):
                raise ValueError("invalid scheduled event")
            for regime in conditions(g,cfg["extra"]):
                rows=list(itertools.islice(stream,len(methods)))
                check_cell(rows,methods,cfg["fallback"])
                if selected_local and s=="local":
                    local_rows[g["id"],regime]=next(x for x in rows if x["m"]==selected_local)
                if selected_local and s not in ("local","external"):
                    # The local screen recorded distances to ES before L was selected.
                    # Validate that field there. In later stages L is its own reference.
                    reference=dict(local_rows[g["id"],regime],first_L=-1)
                    check_cell(rows+[reference],methods+[selected_local],selected_local)
                for r in rows:
                    if (r["g"],r["r"])!=(g["id"],regime):
                        raise ValueError("missing or duplicated cell")
                    validate_row(r,g,donors[g["id"]])
                    physics(w,g,r)
                    totals.setdefault(prefix+r["m"],Counter()).update({k:r[k] for k in METRICS})
                    e=events[prefix+r["m"]]
                    e.update({"episodes":1,"wins":r["win"],"abstentions":int(r["packet"]==ABSENT.hex()),
                              "rejections":int(r["reject"]>=0)})
                    counter+=1
        if next(stream,None) is not None:
            raise ValueError("unregistered records")
        if read(folder/s/"complete.json")["count"]!=counter:
            raise ValueError("incorrect count")
    exceptions=[str(p.relative_to(ROOT)) for p in folder.rglob("*.failure.json")]
    result=dict(profile=profile,groups=len(groups),episodes=sum(v["episodes"] for v in events.values()),
       checkpoints=1,stage_hashes=hashes,donor_wins=sum(d["win"] for d in donors),
       incomplete_packets=sum(d["packet"]==ABSENT.hex() for d in donors),
       donor_steps=sum(d["steps"] for d in donors),donor_hits=sum(d["hits"] for d in donors),
       donor_probes=sum(d["probes"] for d in donors),donor_overrides=sum(d["overrides"] for d in donors),
       costs=totals,events=events,engineering_exceptions=exceptions,
       scopes=names,seconds=time.monotonic()-start,checks="layout, reachability, sender, command physics, coverage, budgets, fallback, factorial")
    if publish:
        dump(REPORTS/f"{profile}-audit.json",result)
    return result
