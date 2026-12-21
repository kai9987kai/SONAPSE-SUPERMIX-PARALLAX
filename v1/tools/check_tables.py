"""Cross-check the published Markdown tables against the unrounded evidence.
This checks transcription, units, row order and rounding. It does not estimate effects.
"""
from __future__ import annotations
from collections import Counter
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import REPORTS,read,filehash
from tools.release import require

PRIMARY=("persistent","random","structured","scene")


def report(name):
    return read(REPORTS/(name+".json"))


def tables(path):
    lines=path.read_text("utf8").splitlines()
    result=[]
    for is_table,block in groupby(lines,key=lambda line:line.startswith("|")):
        if not is_table:
            continue
        rows=[[c.strip().replace("**","") for c in text.strip("|").split("|")] for text in block]
        require(len(rows)>2 and all(len(r)==len(rows[0]) for r in rows),f"malformed table in {path.name}")
        result.append(rows[2:])
    return result


def numbers(s):
    """Avoid parsing link targets or footnote markers as numbers."""
    s=re.sub(r"\[([^]]+)\]\([^)]+\)",r"\1",s)
    s=s.replace("−","-").replace("¹","")
    return [Decimal(x.replace(",","")) for x in re.findall(r"[+-]?[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?",s)]


def compare(cell,expected,label):
    vals=numbers(cell)
    require(len(vals)==len(expected),f"{label} field count. {cell!r} expected {expected}")
    for a,b in zip(vals,expected,strict=True):
        if isinstance(b,int):
            ok=a==b
        else:
            ok=a.as_tuple().exponent==-4 and abs(a-Decimal(str(b)))<=Decimal("0.000050000001")
        require(ok,f"{label} {cell!r} displays {a} with source value {b}")
    return len(vals)


def validate():
    totals=Counter()
    checked={}
    def get(path):
        f=ROOT/path
        blocks=tables(f)
        checked[path]=dict(sha256=filehash(f),tables=len(blocks),rows=sum(map(len,blocks)))
        return blocks
    def row(fields,label,*values):
        require(fields[0].startswith(label),f"unexpected row {fields[0]} for {label}")
        require(len(fields)==1+len(values),f"wrong column count for {label}")
        for i,(field,v) in enumerate(zip(fields[1:],values,strict=True),1):
            if isinstance(v,str):
                require(field==v,f"{label} column {i} text {field!r} expected {v!r}")
                totals["text"]+=1
            else:
                totals["numbers"]+=compare(field,v if isinstance(v,tuple) else (v,),f"{label} column {i}")
        totals["rows"]+=1
    paths=report("decision-paths")
    result=report("confirm-results")
    labels=["Retained","Joint","Healthy","Random","Structured","Wall opening"]
    tests=["transfer","joint","healthy","random","structured","scene"]
    for profile,block in zip(("confirm","replication"),get("VERDICT.md"),strict=True):
        info=report(profile+"-results")
        small=profile=="replication"
        for line,label,test in zip(block,labels,tests,strict=True):
            t=info["tests"][test]
            if test=="joint":
                pair=paths[profile]["primary"]["benefit - mapper"]["raw"]
                a,b=[info["primary_joint_pct"][k] for k in ("benefit","mapper")]
                if not small:
                    label="Primary joint"
            else:
                pair=info["contrasts"]["L"]["persistent" if test=="transfer" else test]
                a,b=pair["left"],pair["right"]
                if not small:
                    a,b=(a,pair["n"]),(b,pair["n"])
            mid=[tuple(pair[k] for k in ("wins","ties","losses")),t["delta_pp"],t["lower_pp"]]
            if small:
                row(line,label,(a,b),*mid)
                size=(pair["n"],)
                if test=="structured":
                    n=pair["independent_clusters"]
                    size=(n,pair["n"]//n)
                totals["numbers"]+=compare(line[0],size,label+" replication size")
            else:
                req=(int(t["minimum_pp"]),int(t["threshold_pp"])) if t["minimum_pp"] is not None else (int(t["threshold_pp"]),)
                row(line,label,a,b,*mid,req,"Pass" if t["passed"] else "Miss")
                require(("≥" in line[-2])==(len(req)==2) and ">" in line[-2],"threshold inequality")
    dev,external,main,learned=get("reports/MECHANISMS.md")
    controls=[
        ("Uncorrected","raw"),("Clean","clean"),("Passive","passive"),
        ("Ordered NW","NW NE SW SE"),("Ordered WN","WN WS EN ES"),("Random","random_pair"),
        ("Seek","seek"),("Compatible","consistent"),("Reactive","reactive"),("Mapper","mapper"),
        ("Checked","map_check map_hint"),("Trust","trust compatible wait2"),("Immediate","I1 I2"),
        ("Delayed","D1 D2 preactive"),("Reset","reset replay4"),("Prefer","agreement task_first"),
        ("Axis","axis ignorant benefit"),("Empty","empty constant shuffle wrong5"),
        ("Three-frame","short_mask transcript")]
    attrs=report("attribution")
    rates=attrs["validation_primary_pct"]
    require(rates["clean"]==rates["oracle"] and rates["consistent"]==rates["local2"]==rates["bounded"],
            "combined rows no longer equivalent")
    for line,(label,methods) in zip(dev,controls,strict=True):
        row(line,label,tuple(rates[k] for k in methods.split()))
        require(line[1].count("%")==len(methods.split()),label+" percentage units")
    for line,key,label in zip(external,("c548","particle","sentinel","visual","column"),
            ("ASCENT","AION particle","AION Sentinel","Prometheus","APEX"),strict=True):
        meta=attrs["filters"][key]
        row(line,label,"Yes" if meta["executed_motion"] else "No",meta["reported_bytes"],
            meta["reset_direct_array_payload"],rates.get(key,"Evaluated in reverse only"))
    path_names=[("Immediate","I2 - I1"),("Delayed dual","D2 - D1"),
        ("Delayed − immediate, single","D1 - I1"),("Delayed − immediate, dual","D2 - I2"),
        ("Benefit","benefit - task_first"),("Axis − benefit","axis - benefit"),
        ("Axis − blind","axis - ignorant"),("Axis − mapper","axis - mapper"),
        ("Linear − benefit","linear - benefit"),("Linear − shuffled","linear - shuffled"),
        ("Linear − prior","linear - prior"),("Shuffled","shuffled - prior"),("Four","empty - mapper")]
    for line,(label,key) in zip(main,path_names,strict=True):
        obs=paths["confirm"]["primary"][key]
        raw=obs["raw"]
        row(line,label,raw["paths_changed"],raw["wins"],raw["ties"],raw["losses"],
            obs["receiver_delta_pp"],raw["calls_delta"])
    sizes=report("training")["sizes"]
    for line,key,label in zip(learned,("tree","linear","mlp","shuffled","prior"),
            ("Depth","Linear","Six","Linear with","Zero"),strict=True):
        output=result["rates"][key]["primary_pct"] if key in result["rates"] else "Outside roster"
        row(line,label,sizes[key]["bytes"],rates[key],output)
    reverse,camera,messages,erasure=get("reports/EXTENSIONS.md")
    rev=report("reverse")["comparisons_vs_local"]
    for line,key,label in zip(reverse,("raw","local","column","trust","immediate","delayed","axis","benefit","true_mask"),
            ("Raw","Local","Original","Trust","Immediate","Delayed","Axis","Benefit","True"),strict=True):
        stats=[rev[k][key] for k in (*PRIMARY[:3],"healthy")]
        row(line,label,*(a["left"] for a in stats),*(sum(x[k] for x in stats) for k in ("calls","probes")))
    exchange=report("exchange")["results"]
    panels=[(a,k) for a in ("0123","6789") for k in ("drift","independent","bursts","swaps")]
    for line,(alphabet,key) in zip(camera,panels,strict=True):
        panel=exchange[alphabet][key]["vs_frame"]
        row(line,alphabet,key.capitalize(),*(panel[k]["left"] for k in
            ("frame","joint_map","strict","rank","free","buy_conflict")),
            panel["buy_conflict"]["purchases"],panel["always_buy"]["left"])
    msg=report("message-controls")
    choices=[("mapper","No wire")]
    for policy in ("benefit","axis"):
        choices.extend((policy+"/"+k,name) for k,name in (("full","Complete mission"),("empty","Empty"),
           ("constant","Constant clear"),("shuffle","Permuted packet"),("wrong5","Unrelated five"),
           ("short_mask","Three-frame word"),("transcript","11-byte transcript")))
    for line,(key,label) in zip(messages,choices,strict=True):
        policy=key.split("/")[0]
        info=msg["rates"][key]
        costs=msg["costs"][key]
        discord="—"
        if key!="mapper" and not key.endswith("/full"):
            pairs=msg["contrasts"][policy+"/full - "+key]
            discord=tuple(sum(pairs[p][k] for p in PRIMARY) for k in ("wins","losses"))
        row(line,policy.capitalize(),label,*(info[k]["wins"] for k in PRIMARY),info["primary_pct"],
            info["primary_joint_pct"],discord,*(sum(s[k] for s in costs.values()) for k in ("probes","calls")))
    for line,key in zip(erasure,("development","confirm","replication"),strict=True):
        data=report("erasure-"+key)
        a,b=data["totals"]["benefit"],data["totals"]["frontier_benefit"]
        paired=data["contrasts"]["benefit"]
        for k in ("wins","losses","ties"):
            require(paired[k]==data["contrasts"]["mapper"][k],"erasure pair disagreement")
        row(line,"["+("internal replication" if key=="replication" else key).capitalize(),a["win"],b["win"],
            (paired["wins"],paired["losses"]),(a["blocked_unknown"],b["blocked_unknown"]))
        totals["numbers"]+=compare(line[0],(data["groups"],),key+" erasure size")
    slices,stresses=get("NEGATIVE_RESULTS.md")
    for line,(condition,slice_key,label) in zip(slices,[
            ("structured","row","Structured, rows"),("structured","column","Structured, held-out columns"),
            ("structured","rect","Structured, rectangular"),("structured","maze","Structured, maze"),
            ("healthy","rect","Healthy, rectangular"),("healthy","maze","Healthy, maze")],strict=True):
        s=result["topology"][slice_key][condition]
        row(line,label,*(s[k] for k in ("n","left","right","wins","losses","delta_pp")))
    for line,key,label in zip(stresses,("stale_healthy","delay","missing","flicker","false_wall","mid_swap"),
            ("Stale","One-tick","Missing","Intermittent","False","Sensor"),strict=True):
        s=result["contrasts"]["L"][key]
        row(line,label,*(s[k] for k in ("n","left","right","wins","ties","losses","delta_pp")))
    require(totals["rows"]==sum(x["rows"] for x in checked.values()),"unchecked table rows")
    return dict(checked=checked,counts=dict(totals),scope="Transcription and rounding of table data, excluding prose and headers.")


if __name__=="__main__":
    print(validate())
