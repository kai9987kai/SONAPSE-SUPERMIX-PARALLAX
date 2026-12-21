"""Development-only selection and mechanism diagnostics. No holdout paths."""
from collections import Counter
import csv
import io
import time

from .audit import read_rows,independent
from .campaign import rank
from .controls import LOCAL,ELIGIBLE,NEGATIVE,RULES,FACTORIAL,TIMING,BYTES
from .io import ROOT,RUNS,REPORTS,read,dump,filehash,atomic,mark,timestamp
from .partition import records
from .statistics import Panel,factorial
from .worlds import PRIMARY

DEV=RUNS/"development"


def ranking(groups,rows,names):
    ranking=rank(rows,groups,names)
    for r in ranking:
        m=r["method"].removeprefix("mapped_")
        if m not in LOCAL:
            # The advice map retains a mask and eligibility flags in addition to L.
            r["bytes"]=(558 if m.startswith("map_") else 550+BYTES.get(m,240))
    return sorted(ranking,key=lambda x:(-x["score"],x["probes"],x["bytes"],x["method"]))


def select(groups):
    spec=read(ROOT/"configs/development.json")
    if filehash(ROOT/"configs/development.json")!=read(REPORTS/"selection-design.json")["sha256"]:
        raise ValueError("development selection rule changed")
    pool=spec["candidate_pool"]
    controls=list(ELIGIBLE)+["mapped_"+m for m in ELIGIBLE if m not in LOCAL]+["map_hint","map_check"]
    learned=["tree","linear","mlp","shuffled","prior"] if (DEV/"learned"/"complete.json").exists() else []
    table=ranking(groups,read_rows("development"),controls+learned)
    local=next(r for r in table if r["method"] in LOCAL)
    if local["method"]!=read(DEV/"fallback.json")["L"]:
        raise ValueError("selection drift")
    rule=next(r for r in table if r["method"] in pool)
    c=rule["method"]
    if learned:
        fit=next(r for r in table if r["method"] in ("tree","linear","mlp"))
        if fit["score"]>=rule["score"]+.01:
            c=fit["method"]
    b=next(r["method"] for r in table if r["method"]!=c and r["method"] in controls)
    return dict(L=local["method"],B=b,C=c,rule=rule["method"],ranking=table)


def mechanisms(which):
    from .jobs import verified
    groups=records("development")
    pairs={}
    out={}
    for r in verified(DEV/which):
        prefix=r["m"][0]
        key=r["g"],r["r"],prefix
        if r["m"].endswith("1"):
            pairs[key]=r
            continue
        x=pairs.pop(key)
        for label in (r["r"],"all"):
            d=out.setdefault(prefix+"_"+label,Counter())
            d["n"]+=1
            d["rejected_after_use"]+=int(x["first"]>=0 and x["reject"]>=0)
            d["action_changes"]+=int(x["path"]!=r["path"])
            d["rescued"]+=int(r["win"]>x["win"])
            d["lost"]+=int(r["win"]<x["win"])
            d["delta_calls"]+=r["calls"]-x["calls"]
            if x["path"]!=r["path"]:
                if x["reject"]<0 or x["path"][:x["reject"]]!=r["path"][:x["reject"]]:
                    raise ValueError("contaminated comparison")
    if pairs:
        raise ValueError("unpaired factorial")
    return out


def table_csv(panel,groups):
    buf=io.StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(["method","regime","partition","wins","n","recipient_pct","donor_wins","joint_pct"])
    for (m,r),cases in sorted(panel.by.items()):
        for label in ("train","validation","all"):
            ids=[i for i in cases if label=="all" or groups[i]["split"]==label]
            if not ids:
                continue
            w=sum(cases[i] for i in ids)
            d=sum(panel.donors[i] for i in ids)
            writer.writerow([m,r,label,w,len(ids),100*w/len(ids),d,50*(w+d)/len(ids)])
    return atomic(REPORTS/"development.csv",buf.getvalue())


def analyse(audit=True):
    t=time.monotonic()
    groups=records("development")
    if audit:
        result=independent("development")
        print("independently checked",result["episodes"],flush=True)
    choice=select(groups)
    panel=Panel(groups,read_rows("development"))
    info=dict(selected=choice,all_rates=panel.win_rates(),validation=panel.win_rates(
             lambda g:g["split"]=="validation"),factorial=factorial(panel),
             mapped_factorial=factorial(panel,"mapped_"),switches=mechanisms("history"),
             mapped_switches=mechanisms("factorial"))
    out=[dump(REPORTS/"development.json",info),table_csv(panel,groups)]
    if audit:
        out.append(REPORTS/"development-audit.json")
    if not (DEV/"learned"/"complete.json").exists():
        out.append(dump(REPORTS/"before-training.json",choice))
    mark("python -m parallax analyse --profile development",t,out,
         "python -m parallax train" if choice["C"]==choice["rule"] and
          not (DEV/"learned").exists() else "python -m parallax power",
         "All pilot and development outcomes remain exploratory.")
    print({k:v for k,v in choice.items() if k!="ranking"})
    print([(r["method"],r["score"]) for r in choice["ranking"][:12]])
    return info
