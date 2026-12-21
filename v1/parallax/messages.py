"""Does a functioning wire carry task value? Separate fixed-message diagnostic."""
from collections import Counter
import time

from .audit import physics,validate_row,read_rows
from .followup import execute,prerequisites
from .io import (ROOT,REPORTS,RUNS,canonical,digest,filehash,read,dump,mark)
from .jobs import verified
from .partition import records
from .runner import compare,treatment
from .statistics import Panel
from .trial import trial
from .worlds import load_target,Timeline,PRIMARY,conditions

PLAN=ROOT/"supplement"/"message-plan.json"
PLAN_SHA="b177ae217f761981b082210473493a29a4e8fac1a95ed3331fc7a44b3d5397ad"


def simulate(data):
    g,d=data
    spec=read(PLAN)
    w=load_target(g)
    for r in conditions(g):
        tl=Timeline(g,r,w)
        for receiver in spec["receivers"]:
            for message in spec["messages"]:
                tag=receiver if message=="full" else message
                wire,cost=treatment(tag,g,r,d)
                row=trial(tl,d,receiver,packet=wire)
                row.update(m=receiver+"/"+message,receiver=receiver,treatment=message,bytes=cost)
                yield row


def analyse(root,spec,groups,donors):
    ref={(x["g"],x["r"],x["m"]):x for x in read_rows("replication") if x["m"] in ("benefit","mapper")}
    audit=Counter()
    expected={a+"/"+b for a in spec["receivers"] for b in spec["messages"]}
    stream=iter(verified(root))

    def checked():
        for g in groups:
            i=g["id"]
            w=load_target(g)
            d=donors[i]
            for r in conditions(g):
                local=ref[i,r,"mapper"]
                rows=[next(stream) for _ in expected]
                if {x["m"] for x in rows}!=expected or any(x["r"]!=r or x["g"]!=i for x in rows):
                    raise ValueError("unpaired rows")
                by={x["m"]:x for x in rows}
                yield local
                for x in rows:
                    tag=x["treatment"]
                    m=x["receiver"]
                    if x["m"]!=m+"/"+tag:
                        raise ValueError("receiver identity changed")
                    canonical_name=m if tag=="full" else tag
                    validate_row(dict(x,m=canonical_name),g,d)
                    physics(w,g,x)
                    audit["physics"]+=1
                    if tag=="empty":
                        if x["path"]!=local["path"]:
                            raise ValueError("null fallback mismatch")
                        audit["identical_empty_fallback"]+=1
                    if tag=="transcript":
                        short=by[m+"/short_mask"]
                        if x["path"]!=short["path"] or x["packet"]!=short["packet"] or x["bytes"]!=11:
                            raise ValueError("different evidence horizon")
                        audit["identical_short_paths"]+=1
                    if x["m"]=="benefit/full":
                        prior=ref[i,r,m]
                        if any(v!=prior[k] for k,v in x.items() if k not in ("m","receiver","treatment")):
                            raise ValueError("different full-wire control")
                        audit["replication_identical"]+=1
                    yield x
        if next(stream,None) is not None:
            raise ValueError("extra rows")

    p=Panel(groups,checked())
    pairs={}
    for receiver in spec["receivers"]:
        a=receiver+"/full"
        for tag in (*spec["messages"][1:],"mapper"):
            b=receiver+"/"+tag if tag!="mapper" else tag
            k=a+" - "+b
            pairs[k]={r:p.paired(a,b,r) for r in sorted(p.regimes)}
            pairs[k]["primary_delta_pp"]=sum(pairs[k][r]["delta_pp"] for r in PRIMARY)/4
            pairs[k]["primary_joint_delta_pp"]=pairs[k]["primary_delta_pp"]/2
    rates=p.win_rates()
    for m,row in rates.items():
        row["primary_joint_pct"]=sum(p.paired(m,"mapper",r)["joint_left_pct"] for r in PRIMARY)/4
    return dict(plan=PLAN_SHA,ledger=filehash(root/"complete.json"),replication_only=True,
          audit=audit,rates=rates,contrasts=pairs,costs={m:{r:p.costs[m,r] for r in sorted(p.regimes)}
                                                     for m in sorted(p.methods)})


def run(workers=2):
    start=time.monotonic()
    lock,_=prerequisites()
    spec=read(PLAN)
    if filehash(PLAN)!=PLAN_SHA or spec["lock"]!=lock:
        raise ValueError("supplement definition drift")
    groups=records("replication")
    donors=read(RUNS/"replication/donors.json")
    if len(groups)!=1536 or len(groups)!=len(donors):
        raise ValueError("incomplete internal replication")
    items=list(zip(groups,donors,strict=True))
    folder=execute("messages",spec,items,simulate,[PLAN,ROOT/"parallax/messages.py"],workers)
    result=analyse(folder,spec,groups,donors)
    path=dump(REPORTS/"message-controls.json",result)
    mark(f"python -m parallax messages --workers {workers}",start,[folder/"complete.json",path],
         "python -m parallax studio","Exploratory only. The six frozen tests are unchanged.")
    print(result["audit"])
    print({k:round(v["primary_pct"],3) for k,v in result["rates"].items()})
