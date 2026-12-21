"""Recompute the six frozen tests and observed D/R/J table directly from evidence.

Standalone. No import from the study, controller, own scoring library or training.
This program deliberately refuses unfinished or unaudited cohorts.
"""
from __future__ import annotations
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
import math
import os
import sys
from pathlib import Path

for variable in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS",
                 "VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[variable]="1"
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RUNS=ROOT/"runs"
REPORTS=ROOT/"reports"
NAMES=("transfer","joint","healthy","random","structured","scene")
MAIN=("persistent","random","structured","scene")
SPARSE_CUTOFF=12
TAIL=1/120


def require(test,reason):
    if not test:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def object_sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()


def strata(g):
    if g["family"]=="ordinary":
        yield from ("persistent","random","scene","stale_healthy")
        if g["stress"]:
            yield from ("delay","missing","flicker","false_wall","mid_swap")
    else:
        yield "healthy" if g["family"]=="healthy" else "structured"


def read_stage(folder):
    seal=load(folder/"complete.json")
    config=load(folder/"config.json")
    require(not seal["exceptions"] and seal["key"]==object_sha(config),"unsealed stage")
    require(len(seal["shards"])==config["shards"]==len(list(folder.glob("*.ok")))
            ==len(list(folder.glob("*.jsonl.gz"))),"extra or missing shard")
    n=0
    for j,expected in enumerate(seal["shards"]):
        path=folder/f"{j:05d}.ok"
        require(sha(path)==expected,"changed completion marker")
        meta=load(path)
        payload=folder/f"{j:05d}.jsonl.gz"
        require(meta["index"]==j and meta["key"]==seal["key"] and sha(payload)==meta["sha256"],
                "damaged shard")
        seen=0
        with gzip.open(payload,"rb") as f:
            for line in f:
                seen+=1
                yield json.loads(line)
        require(seen==meta["count"],"shard row count")
        n+=seen
    require(n==seal["count"],"stage row count")


def load_panel(profile):
    report=REPORTS/f"{profile}-results.json"
    require(report.is_file(),"wait for the complete audited and reported cohort")
    lock=load(RUNS/"freeze/protocol.json")
    digest=lock.pop("digest")
    audit=load(REPORTS/f"{profile}-audit.json")
    require(object_sha(lock)==digest==audit["lock"] and not audit["engineering_exceptions"],"audit seal")
    spec=lock["config"]
    require(tuple(spec["test_family"])==NAMES and tuple(spec["primary"])==MAIN,"different estimands")
    sub=spec if profile=="confirm" else spec["replication"]
    arms=sub["methods"]
    folder=RUNS/profile
    groups=load(folder/"groups.json")["groups"]
    donors=load(folder/"donors.json")
    job=load(folder/"locked/config.json")
    require(len(groups)==len(donors)==sub["groups"] and [g["id"] for g in groups]==list(range(len(groups))),
           "cohort or order drift")
    require(job["groups"]==object_sha(groups) and job["donors"]==object_sha(donors) and job["lock"]==digest,
            "wrong input commitment")
    require(job["methods"]==arms and len(set(arms))==len(arms),"method roster")
    for k,v in audit["stage_hashes"].items():
        require(sha(folder/k/"complete.json")==v,"stage changed after audit")
    for d,f in zip(donors,read_stage(folder/"sender"),strict=True):
        require(all(d[k]==v for k,v in f.items()),"different deployment")
    expected={(g["id"],r) for g in groups for r in strata(g)}
    data=collections.defaultdict(dict)
    count=0
    for row in read_stage(folder/"locked"):
        i,r,m=row["g"],row["r"],row["m"]
        key=i,r
        require(key in expected and m in arms and m not in data[key],"duplicate or unexpected trial")
        require(row["checkpoint"]==lock["core"][:16] and row["D"]==donors[i]["win"],"pair mismatch")
        require(row["win"] in (0,1) and row["win"]==int(row["pickups"]==5),"binary outcome")
        data[key][m]=row["win"]
        count+=1
    require(count==len(expected)*len(arms)==audit["episodes"],"missing trial")
    require(set(data)==expected and all(set(x)==set(arms) for x in data.values()),"missing cell")
    return groups,donors,data,spec,sub,digest


def risk_interval(rate,n,alpha):
    """Both sides of the Bernoulli divergence ball for independent bounded means."""
    def div(q):
        return ((rate*math.log(rate/q) if rate>0 else 0.)+
                ((1-rate)*math.log((1-rate)/(1-q)) if rate<1 else 0.))
    def limit(x):
        if x==rate:
            return x
        lo,hi=rate,x
        for _ in range(70):
            mid=(lo+hi)/2
            if mid==lo or mid==hi:
                break
            if n*div(mid)>-math.log(alpha):
                hi=mid
            else:
                lo=mid
        return lo
    return limit(0.),limit(1.)


def clusters(groups,data,c,l,b):
    units=collections.defaultdict(lambda:collections.defaultdict(list))
    for g in groups:
        i=g["id"]
        def diff(r,x):
            return data[i,r][c]-data[i,r][x]
        f=g["family"]
        v=[0.]*6
        stratum=g["topology"]
        if f=="ordinary":
            v[0],v[3],v[5]=[diff(r,l) for r in ("persistent","random","scene")]
            v[1]=sum(diff(r,b) for r in ("persistent","random","scene"))/8
        elif f=="healthy":
            v[2]=diff("healthy",l)
        else:
            require(f in ("row","column"),"unknown structural orientation")
            stratum,f=f,"structured"
            v[4]=diff("structured",l)
            v[1]=diff("structured",b)/8
        units[f,stratum][g["cluster"]].append(v)
    levels={}
    for k,cl in sorted(units.items()):
        matrix=np.asarray([cl[g] for g in sorted(cl)],float)
        levels[k]=matrix.sum(axis=1)/matrix.shape[1]
    return levels


def evaluate(groups,data,spec,seed,nrep):
    arrays=clusters(groups,data,spec["C"],spec["L"],spec["B"])
    pooled={f:np.concatenate([x for (g,h),x in arrays.items() if g==f])
              for f in ("healthy","ordinary","structured")}
    rng=np.random.default_rng(seed)
    samples=np.zeros((nrep,6))
    point=np.zeros(6)
    for (f,k),table in arrays.items():
        n=len(table)
        weight=n/len(pooled[f])
        point+=table.mean(0)*weight
        counts=collections.Counter(map(tuple,table.tolist()))
        keys=sorted(counts)
        mass=[counts[v]/n for v in keys]
        # Reproduce the exact draw schedule from the protocol using an independent histogram.
        for i in range(0,nrep,1000):
            j=min(i+1000,nrep)
            draws=rng.multinomial(n,mass,size=j-i)
            samples[i:j]+=weight*(draws@np.asarray(keys))/n
    lo=np.sort(samples,axis=0)[math.floor((nrep-1)*TAIL)]
    support=[{"ordinary":1},{"ordinary":.375,"structured":.125},{"healthy":1},
             {"ordinary":1},{"structured":1},{"ordinary":1}]
    result={}
    for j,key in enumerate(NAMES):
        sparse=False
        guard=0.
        for family,w in support[j].items():
            xs=pooled[family][:,j]/w
            sparse|=min((xs<0).sum(),(xs>0).sum())<SPARSE_CUTOFF
            alpha=TAIL/(2*len(support[j]))
            gain=risk_interval(np.maximum(xs,0).mean(),len(xs),alpha)[0]
            loss=risk_interval(np.maximum(-xs,0).mean(),len(xs),alpha)[1]
            guard+=w*(gain-loss)
        lower=min(guard,lo[j]) if sparse else lo[j]
        point_goal=spec["effect_floors_pp"][j]
        passed=100*lower>spec["strict_lower_thresholds_pp"][j] and (
                point_goal is None or 100*point[j]>=point_goal)
        result[key]=dict(delta_pp=float(100*point[j]),bootstrap_lower_pp=float(100*lo[j]),
            finite_lower_pp=float(100*guard),lower_pp=float(100*lower),
            sparse_guard=bool(sparse),passed=bool(passed))
    return result,{k:len(v) for k,v in pooled.items()}


def outcome_table(data,donors,spec,arms):
    rows=[]
    for r in sorted({r for i,r in data}):
        ids=sorted(i for i,k in data if k==r)
        d=sum(donors[i]["win"] for i in ids)
        for m in sorted(arms):
            wins=sum(data[i,r][m] for i in ids)
            losses,rescues,ties=0,0,0
            for i in ids:
                delta=data[i,r][m]-data[i,r][spec["L"]]
                rescues+=delta==1
                ties+=delta==0
                losses+=delta==-1
            rows.append(dict(regime=r,method=m,n=len(ids),donor_wins=d,wins=wins,
                 joint_pct=50*(wins+d)/len(ids),pct=100*wins/len(ids),
                 vs_L_wins=rescues,vs_L_ties=ties,vs_L_losses=losses,
                 vs_L_delta_pp=100*(rescues-losses)/len(ids)))
    return rows


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--profile",required=True,choices=("confirm","replication"))
    cli.add_argument("--write",action="store_true",help="save a separate table and receipt in reports")
    args=cli.parse_args()
    profile=args.profile
    g,d,data,spec,sub,lock=load_panel(profile)
    seed=spec["bootstrap"]["seed"] if profile=="confirm" else sub["bootstrap_seed"]
    draws=spec["bootstrap"]["draws"] if profile=="confirm" else sub["draws"]
    require(draws==50000 and math.isclose(spec["bootstrap"]["alpha"]/6,TAIL),"bound design")
    tests,n=evaluate(g,data,spec,seed,draws)
    rates=outcome_table(data,d,spec,sub["methods"])
    # Read the published outcomes only after computing all local estimates.
    expected=load(REPORTS/f"{profile}-results.json")
    require(expected["lock"]==lock,"published lock")
    discrepancies=[]
    for k,v in tests.items():
        for item,number in v.items():
            delta=abs(number-expected["tests"][k][item])
            require(delta<1.e-10,f"bound disagreement {k} {item}")
            discrepancies.append(delta)
    with (REPORTS/f"{profile}-outcomes.csv").open(encoding="utf8") as f:
        table={(r["regime"],r["method"]):r for r in csv.DictReader(f)}
    require(len(table)==len(rates),"published rate count")
    for row in rates:
        r,m=row["regime"],row["method"]
        ref=table[r,m]
        for k in row.keys()-{"regime","method","donor_wins"}:
            require(abs(row[k]-float(ref[k]))<1.e-10,f"published rate {r}/{m} {k}")
        require(row["donor_wins"]==expected["comparisons"][m][r]["donor_wins"],"donor count")
    require(not any(m=="parallax" or m.startswith("parallax.") for m in sys.modules),"policy dependency")
    evidence=dict(profile=profile,digest=lock,tests=tests,clusters=n,methods=len(sub["methods"]),
            groups=len(g),episodes=len(data)*len(sub["methods"]),rates=len(rates),draws=draws,seed=seed,
            program=sha(Path(__file__)),max_abs_bound_error_pp=float(max(discrepancies)),
            study_modules_imported=0,numpy=np.__version__)
    if args.write:
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=rates[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rates)
        for suffix,payload in (("csv",buf.getvalue()),("json",json.dumps(evidence,indent=2,sort_keys=True)+"\n")):
            dest=REPORTS/f"{profile}-independent.{suffix}"
            tmp=dest.with_name(dest.name+f".{os.getpid()}.part")
            tmp.write_bytes(payload.encode())
            os.replace(tmp,dest)
    print(json.dumps(evidence,indent=2))


if __name__=="__main__":
    main()
