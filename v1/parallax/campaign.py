"""Run one common donor stage and the paired policy stages for a profile."""
import time
from .controls import STAGES, LOCAL, ELIGIBLE, BYTES
from .jobs import stage, senders, verified
from .partition import cohort, COUNTS, SEEDS
from .io import RUNS, REPORTS, dump, read, mark, verify, space
from .worlds import PRIMARY


def rank(rows,groups,methods):
    """Validation only. Each development sensor is a singleton cluster."""
    scores={m:{regime:[0,0,0] for regime in PRIMARY} for m in methods}
    for r in rows:
        if groups[r["g"]]["split"]=="validation" and r["r"] in PRIMARY and r["m"] in scores:
            slot=scores[r["m"]][r["r"]]
            slot[0]+=r["win"]
            slot[1]+=r["probes"]
            slot[2]+=1
    out=[]
    for m in methods:
        entries=list(scores[m].values())
        if any(x[2]==0 for x in entries):
            raise ValueError(f"missing validation stratum {m}")
        out.append(dict(method=m,score=sum(x[0]/x[2] for x in entries)/4,
                    probes=sum(x[1]/x[2] for x in entries)/4,bytes=BYTES.get(m,1024),
                    cells=scores[m]))
    return sorted(out,key=lambda e:(-e["score"],e["probes"],e["bytes"],e["method"]))


def develop(profile,n,workers=1,through="rules"):
    if profile not in COUNTS or (n is not None and n!=COUNTS[profile]):
        raise ValueError("cohort size must match the predeclared profile")
    start=time.monotonic()
    verify()
    space(True)
    folder=RUNS/profile
    groups=cohort(profile)
    donors=senders(profile,groups,SEEDS[profile],workers)
    fallback="ES"
    artifacts=[folder/"groups.json",folder/"donors.json",folder/"sender"/"complete.json"]
    if profile in ("smoke","profile"):
        names=sum((STAGES[k] for k in ("local","factorial","rules")),())
        if profile=="smoke":
            names+=STAGES["external"]
        stage(profile,"screen",groups,names,donors,fallback,workers,shard=8,extra=profile=="smoke")
        artifacts.append(folder/"screen"/"complete.json")
    else:
        for key in ("local","factorial","rules","external"):
            if key=="external":
                selected=[g for g in groups if g["split"]=="validation"]
            else:
                selected=groups
            stage(profile,key,selected,STAGES[key],donors,fallback,workers,shard=8,extra=key!="external")
            artifacts.append(folder/key/"complete.json")
            if key=="local":
                table=rank(verified(folder/key),groups,LOCAL)
                fallback=table[0]["method"]
                artifacts.append(dump(folder/"fallback.json",dict(L=fallback,rank=table)))
                print("local selected",fallback,table[0]["score"],flush=True)
            if through==key:
                break
    next_cmd={"smoke":"python -m parallax run --profile profile --groups 128",
              "profile":"python -m parallax run --profile development --groups 512",
              "development":"python -m parallax analyse --profile development"}[profile]
    mark(f"python -m parallax run --profile {profile} --groups {len(groups)} --workers {workers} --through {through}",
         start,artifacts,next_cmd,"Development or timing only. No confirmation outcomes.")
