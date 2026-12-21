"""Print paired outcomes and method comparisons from the two completed reports."""
from __future__ import annotations
import csv
import argparse
import json
import time
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import ROOT,REPORTS,RUNS,read,atomic,mark,filehash
from parallax.protocol import verify_lock

LABELS={"persistent":"Retained","random":"Random replacement","structured":"Structured replacement",
    "scene":"Wall opened","healthy":"Healthy","stale_healthy":"Stale on healthy","delay":"One tick delay",
    "missing":"Missing cells","flicker":"Intermittent flips","false_wall":"False walls","mid_swap":"Mid-mission swap"}
GOALS=dict(transfer="Retained R",joint="Primary J",healthy="Healthy R",random="Random R",
           structured="Structured R",scene="Wall opened R")
MAIN=list(LABELS)[:4]
ROLES={"mapper":"L and B","benefit":"C","map_hint":"Immediate map","map_check":"Checked map",
       "oracle":"Privileged mask","clean":"Clean reference","raw":"Uncorrected",
       "shuffled":"Permuted labels","linear":"Fitted","prior":"Prior only","empty":"Four zero bytes",
       "I1":"Immediate single","I2":"Immediate dual","D1":"Delayed single","D2":"Delayed dual",
       "consistent":"Mask filter","axis":"Axis probe","ignorant":"Blind probe","task_first":"Task first",
       "trust":"Trust"}

def percentage(x):
    return f"{x:.4f}%"


def pp(x):
    return f"{x:+.4f}" if x else "0.0000"


def table(title,rows):
    fields=title.split("|")
    lines=["| "+" | ".join(fields)+" |","|---|"+"---:|"*(len(fields)-1)]
    for row in rows:
        if len(row)!=len(fields):
            raise ValueError("table width")
        lines.append("| "+" | ".join(map(str,row))+" |")
    return lines+[""]


def report(profile):
    path=REPORTS/(profile+"-results.json")
    data=read(path)
    c=data["candidate"]
    b=data["competitor"]
    if data["lock"]!=verify_lock()["digest"] or b!=data["local"]:
        raise ValueError("verify comparator")
    audit=read(REPORTS/(profile+"-audit.json"))
    if audit["lock"]!=data["lock"] or audit["episodes"]!=data["episodes"]:
        raise ValueError("audit mismatch")
    with (REPORTS/f"{profile}-outcomes.csv").open(encoding="utf8") as f:
        detail=list(csv.DictReader(f))
    costs=audit["costs"]
    title="Confirmation" if profile=="confirm" else "Separate internal replication"
    lines=[f"## {title}","",f"{data['groups']:,} unique courier deployments. "
        f"{audit['donor_wins']:,} courier wins. {audit['incomplete_packets']:,} four-byte abstentions. "
        f"{data['episodes']:,} receiver trials across {len(data['rates'])} methods. "
        f"[Results]({profile}-results.json) · [CSV]({profile}-outcomes.csv) · [All rescues and losses]({profile}-discordance.csv)",""]
    lines+=table("Endpoint|Δ pp|One-sided lower pp|Percentile pp|Finite guard applied|Point floor pp|Strict bound pp|Decision",
       ([GOALS[k],pp(x["delta_pp"]),pp(x["lower_pp"]),pp(x["bootstrap_lower_pp"]),
         "yes" if x["sparse_guard"] else "no","—" if x["minimum_pp"] is None else pp(x["minimum_pp"]),
         "> "+pp(x["threshold_pp"]),"Pass" if x["passed"] else "Miss"] for k in GOALS for x in (data["tests"][k],)))
    comparisons=data["contrasts"]["L"]
    lines+=table("Condition|Pairs|Units|Sender wins|C wins|L wins|Rescued|Tied|Lost|Δ R pp|Δ J pp",
       ([label,x["n"],x["independent_clusters"],x["donor_wins"],x["left"],x["right"],
         x["wins"],x["ties"],x["losses"],pp(x["delta_pp"]),pp(x["joint_delta_pp"])]
         for k,label in LABELS.items() for x in (comparisons[k],)))
    lines+=["### Timing and memory","", "Each cell compares the dual arm with the single arm. The interaction subtracts the delayed contrast from the immediate one. There is no extra test of significance for these rows.",""]
    def cell(x):
        return [x["wins"],x["ties"],x["losses"],pp(x["delta_pp"])]
    lines+=table("Condition|I rescued|I tied|I lost|I Δ pp|D rescued|D tied|D lost|D Δ pp|Interaction pp",
        ([label,*cell(x["immediate"]),*cell(x["delayed"]),pp(x["interaction_i_minus_d_pp"])]
         for k,label in LABELS.items() for x in (data["factorial"][k],)))
    lines+=["### Methods in observed joint-score order","",
       "The prespecified comparator stays fixed regardless of this ordering. Clean input and true-mask arms have privileged information. Probes, calls and blocked commands include every condition, including stress tests. Calls are receiver forwards.",""]
    order=sorted(data["rates"],key=lambda m:(-data["primary_joint_pct"][m],m))
    for m in order:
        for name in ("steps","probes","hits","calls","bytes"):
            if costs[m][name]!=sum(int(r[name]) for r in detail if r["method"]==m):
                raise ValueError(f"cost mismatch {m} {name}")
    lines+=table("Method|Role|Primary R|Primary J|C − arm J pp|Probes|Blocked commands|GRU calls|Wire B",
         ([m,ROLES[m],percentage(data["rates"][m]["primary_pct"]),percentage(data["primary_joint_pct"][m]),
           pp(data["primary_joint_pct"][c]-data["primary_joint_pct"][m]),costs[m]["probes"],
           costs[m]["hits"],costs[m]["calls"],costs[m]["bytes"]] for m in order))
    lines+=["### Layout and device strata","",
       "A layout slice can contain the same sensor identities as another layout slice. The full orientation comparison uses disjoint row and column identities.",""]
    lines+=table("Stratum|Condition|Pairs|Units|C wins|L wins|Rescued|Tied|Lost|Δ R pp",
        ([k,LABELS[r],x["n"],x["independent_clusters"],x["left"],x["right"],*cell(x)]
         for k in ("rect","maze","row","column") for r in LABELS if r in data["topology"][k]
         for x in (data["topology"][k][r],)))
    lines+=["### Retention scenarios","",
       "Projected joint differences in points per mission. Each column allocates one source across the named number of recipients. Only single-recipient paired deployments were measured.",""]
    projections=data["projections"]
    def gap(other,rate,n):
        p,=(p for p in projections if (p["alternative"],p["retention"],p["recipients"])==(other,rate,n))
        return pp(p[c]-p[b])
    lines+=table("Alternative|Retained|1 recipient|2 recipients|4 recipients|8 recipients",
        ([m,f"{int(rate*100)}%",*[gap(m,rate,n) for n in (1,2,4,8)]]
         for m in ("random","structured") for rate in (0,.25,.5,.75,1.)))
    return lines


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--profile",choices=("confirm","replication"),help="inspect one completed profile")
    args=cli.parse_args()
    if args.profile:
        print("\n".join(report(args.profile)))
        return
    start=time.monotonic()
    lines=["# Paired score tables","",
      "C is the two-memory benefit rule. The local mapper is both L and B. R is receiver success. J gives equal weight to sender and receiver. Primary means give the first four conditions equal weight. A rescue is a win for the left policy alone, a loss is a win for its comparator alone. A tie includes joint failure as well as joint success.","",
      "Bounds use the fixed one-sided family procedure with 50,000 resamples. Every other contrast is descriptive. The method comparison includes stress, calibration and information controls. The two cohorts have the same model checkpoints and separate samples.",""]
    for profile in ("confirm","replication"):
        lines.extend(report(profile))
    output=atomic(REPORTS/"COMPARISONS.md","\n".join(lines).rstrip()+"\n")
    mark("python -B tools/comparisons.py",start,[output],"python -B tools/final_check.py",
         "No new inferential endpoints. Counts checked against the original audit.")
    print(output,filehash(output))


if __name__=="__main__":
    main()
