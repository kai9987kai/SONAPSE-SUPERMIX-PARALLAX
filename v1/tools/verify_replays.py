"""Join the raw episode records to both kinds of replay receipt using only the standard library.

This never calls a policy, simulator or estimator. It recomputes the byte commitments
of all replayed dictionaries and the independent totals expected from both C targets.
"""
from __future__ import annotations
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUNS=ROOT/"runs"
REPORTS=ROOT/"reports"
PROFILES=("development","confirm","replication")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def check(value,why):
    if not value:
        raise ValueError(why)


def conditions(g):
    if g["family"]=="ordinary":
        base=("persistent","random","scene","stale_healthy")
        return base+("delay","missing","flicker","false_wall","mid_swap") if g["stress"] else base
    check(g["family"] in ("healthy","row","column"),"family")
    return ("healthy",) if g["family"]=="healthy" else ("structured",)


def raw(folder):
    cfg=read(folder/"config.json")
    stage=read(folder/"complete.json")
    key=digest(cfg)
    check(stage["key"]==key and not stage["exceptions"],"wrong parent stage")
    check(len(stage["shards"])==cfg["shards"],"raw roster")
    for i,h in enumerate(stage["shards"]):
        marker=folder/f"{i:05d}.ok"
        data=folder/f"{i:05d}.jsonl.gz"
        check(sha(marker)==h,"raw marker changed")
        rec=read(marker)
        check(rec["key"]==key and rec["index"]==i and rec["sha256"]==sha(data),"raw payload")
        block=gzip.decompress(data.read_bytes()).splitlines()
        check(len(block)==rec["count"],"wrong raw count")
        yield i,[json.loads(line) for line in block]


def replay_record(groups,senders,receivers,methods):
    """Require unique keys and hash donor then complete method dictionaries in observation order."""
    h=hashlib.sha256()
    ids=[g["id"] for g in groups]
    check([x["g"] for x in senders]==ids,"missing or unordered senders")
    by_key={(x["g"],x["r"],x["m"]):x for x in receivers}
    check(len(by_key)==len(receivers),"duplicate receiver")
    check(len(set(methods))==len(methods),"duplicate method")
    stats=Counter()
    for g,d in zip(groups,senders,strict=True):
        h.update(canonical(d))
        stats.update(senders=1,sender_ticks=d["steps"])
        for condition in conditions(g):
            matched={}
            for method in methods:
                key=g["id"],condition,method
                check(key in by_key,"missing receiver "+str(key))
                x=by_key.pop(key)
                check(x["D"]==d["win"] and len(x["path"])==x["steps"],"donor or path")
                matched[method]=x
            stats.update(conditions=1,receivers=len(methods),
                         ticks=sum(v["steps"] for v in matched.values()),
                         calls=sum(v["calls"] for v in matched.values()))
            h.update(canonical(matched))
    check(not by_key,"unexpected receiver")
    return dict(groups=ids,counts=dict(stats),matched=h.hexdigest())


def verify_record(record,expected,key,idx):
    check(record["key"]==key and record["index"]==idx,"replay identity")
    for name,value in expected.items():
        check(record[name]==value,f"independent replay {name} mismatch in {idx}")


def add_native(dst,x,first):
    """Each native segment also has three malformed tests on group IDs 0, 1 and 2."""
    m=x["m"]
    if m not in ("benefit","mapper"):
        return
    dst[m+"_episodes"]+=1
    dst[m+"_ticks"]+=x["steps"]
    dst.update(calls=x["calls"],ticks=x["steps"],wins=x["win"],snapshots=int(x["steps"]>2))
    if m=="benefit":
        dst.update(packet_use_ticks=x["used"],rejections=int(x["reject"]>=0),probes=x["probes"])
    elif x["g"]<3 and x["r"]==first:
        # Invalid words use the same mapper commands but still run a shadow local forward.
        n=3*x["steps"]
        dst.update(benefit_episodes=3,benefit_ticks=n,malformed_fallback=3,
                   calls=n,ticks=n,wins=3*x["win"],snapshots=3*int(x["steps"]>2))


def check_native(profile,expected,groups):
    home=RUNS/profile
    folder=RUNS/"native-parity"/profile
    report=read(REPORTS/f"native-paired-{profile}.json")
    cfg=read(folder/"config.json")
    key=digest(cfg)
    summary="development" if profile=="development" else profile+"-results"
    check(report["passed"] and report["config"]==sha(folder/"config.json"),"native metadata")
    check(cfg["cohort"]==sha(home/"groups.json") and cfg["donors"]==sha(home/"donors.json") and
          cfg["inputs"]==sha(REPORTS/(summary+".json")),"native inputs")
    check(cfg["x64"]==read(REPORTS/"build-parallax.json")["binary_sha256"] and
          cfg["arm64"]==read(REPORTS/"build-arm64.json")["probe"],"different native artifacts")
    check(cfg["methods"]==["mapper","benefit"] and cfg["groups"]==groups==report["full_groups"] and
          cfg["chunk"]==64 and cfg["shards"]==len(expected)==len(report["segments"]),"native dimensions")
    limits=read(ROOT/"native/tolerances.json")
    check(report["tolerances"]==limits,"native tolerances changed")
    maxima={a:dict(hidden_abs=0.,logits_abs=0.) for a in ("x64","arm64")}
    total=Counter()
    for i,(h,counts) in enumerate(zip(report["segments"],expected,strict=True)):
        marker=folder/f"{i:04d}.ok"
        check(sha(marker)==h,"native marker")
        row=read(marker)
        check(row["key"]==key and row["first"]==64*i and row["last"]==64*(i+1)-1 and
              row["groups"]==64,"native order")
        check(Counter(row["counts"])==counts,f"{profile} native {i} expected {counts} got {row['counts']}")
        for arch,values in maxima.items():
            for label in values:
                value=row[arch][label]
                check(0<=value<=limits[label],"invalid numeric error")
                values[label]=max(values[label],value)
        total.update(counts)
    check(dict(total)==report["counts"] and maxima==report["maxima"],"native rollup")
    return dict(markers=len(expected),counts=dict(total),maxima=maxima)


def verify(profile):
    home=RUNS/profile
    groups=read(home/"groups.json")["groups"]
    donors=read(home/"donors.json")
    check(len(groups)==len(donors) and len(groups)%64==0,"native chunk count")
    buckets=[Counter() for _ in range(len(groups)//64)]
    for i,(g,d) in enumerate(zip(groups,donors,strict=True)):
        check(i==g["id"]==d["g"],"group order")
        buckets[i//64].update(sender_packets=1,sender_ticks=d["steps"])
    checked=Counter()
    result={}
    if profile=="development":
        for stage in ("local","choices"):
            for _,block in raw(home/stage):
                for x in block:
                    add_native(buckets[x["g"]//64],x,conditions(groups[x["g"]])[0])
    else:
        folder=RUNS/"recheck"/(profile+"-all")
        cfg=read(folder/"config.json")
        key=digest(cfg)
        rec=read(REPORTS/("recheck-"+profile+"-all.json"))
        check(rec["passes"] and rec["inputs"]==sha(folder/"config.json") and
              cfg["coverage"]=="all" and cfg["size"]==16 and cfg["kept"]==list(range(len(groups))),
              "alternate replay coverage")
        check(cfg["methods"]==read(home/"locked/config.json")["methods"],"replay methods")
        n=0
        for (i,ds),(j,rows) in zip(raw(home/"sender"),raw(home/"locked"),strict=True):
            check(i==j==n,"different raw stage order")
            for d in ds:
                check(all(v==donors[d["g"]][k] for k,v in d.items()),"changed donor")
            marker=folder/f"{i:05d}.ok"
            check(rec["segments"][marker.name]==sha(marker),"alternate replay marker")
            expected=replay_record(groups[16*i:16*(i+1)],ds,rows,cfg["methods"])
            verify_record(read(marker),expected,key,i)
            checked.update(expected["counts"])
            for x in rows:
                if x["m"] in ("mapper","benefit"):
                    add_native(buckets[i//4],x,conditions(groups[x["g"]])[0])
            n+=1
        check(len(rec["segments"])==n==len(groups)//16 and dict(checked)==rec["counts"],"replay rollup")
        result["alternate"]=dict(markers=n,counts=dict(checked),source=sha(REPORTS/("recheck-"+profile+"-all.json")))
    result["native"]=check_native(profile,buckets,len(groups))
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile",choices=PROFILES,action="append")
    args=cli.parse_args()
    for name in args.profile or PROFILES:
        print(name,verify(name),flush=True)
