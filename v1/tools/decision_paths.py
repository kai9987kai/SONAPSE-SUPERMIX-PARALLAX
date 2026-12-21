"""Describe matched path differences. This tool never changes policies or fits a new selector."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
import io
import itertools
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.independent_score import read_stage, require, sha, load, strata, MAIN
from parallax.io import REPORTS, RUNS, atomic, dump, mark, space
from parallax.protocol import verify_lock


PAIRS=(
    ("benefit","mapper"), ("axis","benefit"), ("axis","mapper"),
    ("axis","ignorant"), ("benefit","task_first"),
    ("linear","benefit"), ("linear","axis"), ("linear","prior"), ("linear","shuffled"),
    ("shuffled","prior"), ("prior","mapper"), ("map_check","mapper"),
    ("map_hint","mapper"), ("consistent","raw"), ("empty","mapper"),
    ("I2","I1"), ("D2","D1"), ("D1","I1"), ("D2","I2")
)


def delta(x,y):
    pause=x["probe_ticks"] ^ y["probe_ticks"]
    debit=(pause & -pause).bit_length()-1
    first=-1
    if x["path"]!=y["path"]:
        first=next((t for t,(s,u) in enumerate(zip(x["path"],y["path"])) if s!=u),-1)
        require(first>=0,"one controller stopped early on an identical command prefix")
    else:
        require(all(x[k]==y[k] for k in ("win","steps","hits","pickups")),
                "same commands with different physical outcomes")
    if x["m"] in ("I2","D2") and y["m"]==x["m"][0]+"1":
        require(x["reject"]==y["reject"] and x["post_reject"]==first and
                (first==-1 or 0<=x["reject"]<=first),"factorial timing violation")
    if (x["m"],y["m"])==("empty","mapper"):
        require(debit==first==-1,"unmatched empty path")
    v=x["win"]-y["win"]
    # A diagnostic and a task move may have the identical physical command.
    # Record that separately from the first command which actually diverges.
    return dict(n=1,success_left=x["win"],success_right=y["win"],wins=int(v>0),ties=int(v==0),
      losses=int(v<0),paths_changed=int(first!=-1),debit_schedules_changed=int(debit!=-1),
      same_path_different_debits=int(first==-1 and debit!=-1),
      earlier_debit_difference=int(0<=debit<first),
      probe_at_first_diff=int(first>=0 and ((x["probe_ticks"]|y["probe_ticks"])>>first)&1),
      first_diff_before_8=int(0<=first<8),probes_delta=x["probes"]-y["probes"],
      hits_delta=x["hits"]-y["hits"],calls_delta=x["calls"]-y["calls"],
      blocked_probes_delta=x["blocked_probes"]-y["blocked_probes"],
      steps_delta=x["steps"]-y["steps"])


def failures(x,y):
    all_blocked=x["hits"]==x["steps"]==60
    all_agree=x["agree_blocked"]==60
    if all_agree:
        require(all_blocked and not x["win"] and not x["probes"] and x["reject"]<0,
                "impossible prolonged agreement")
    lost=x["win"]<y["win"]
    return dict(n=1,regressions=int(lost),blocked_all=int(all_blocked),
        blocked_all_regressions=int(lost and all_blocked),agreed_blocked_all=int(all_agree),
        agreed_blocked_all_regressions=int(lost and all_agree),
        agreed_blocked_all_one_direction=int(all_agree and len(set(x["path"]))==1),
        agreed_blocked_all_mapper_also_failed=int(all_agree and not y["win"]),
        blocked_40_or_more=int(x["hits"]>=40),blocked_40_or_more_regressions=int(lost and x["hits"]>=40),
        mapper_blocked_all=int(y["hits"]==60),mapper_blocked_40_or_more=int(y["hits"]>=40))


def rows(profile):
    folder=RUNS/profile
    path=REPORTS/(profile+"-results.json")
    result=load(path)
    require(result["lock"]==verify_lock()["digest"],"not frozen")
    audit=load(REPORTS/(profile+"-audit.json"))
    require(not audit["engineering_exceptions"] and
            audit["stage_hashes"]["locked"]==sha(folder/"locked/complete.json"),"stale audit")
    methods=set(result["rates"])
    pairs=[(a,b) for a,b in PAIRS if a in methods and b in methods]
    groups=load(folder/"groups.json")["groups"]
    by_pair=defaultdict(Counter)
    by_failure=defaultdict(Counter)
    stream=iter(read_stage(folder/"locked"))
    total=0
    for g in groups:
        idx=g["id"]
        for r in strata(g):
            cell={x["m"]:x for x in itertools.islice(stream,len(methods))}
            require(set(cell)==methods and all((x["g"],x["r"])==(idx,r) for x in cell.values()),
                    "unpaired cell")
            total+=len(cell)
            for a,b in pairs:
                by_pair[a,b,r].update(delta(cell[a],cell[b]))
            info=failures(cell["benefit"],cell["mapper"])
            by_failure[r].update(info)
            if r=="structured":
                by_failure[g["family"]].update(info)
    require(next(stream,None) is None and total==result["episodes"],"study count")
    out=[]
    for (a,b,r),count in sorted(by_pair.items()):
        an=result["rates"][a][r]
        bn=result["rates"][b][r]
        require(count["n"]==an["n"]==bn["n"] and count["success_left"]==an["wins"]
             and count["success_right"]==bn["wins"],"score drift")
        require(count["wins"]+count["losses"]+count["ties"]==count["n"],"paired coverage")
        if "benefit" in (a,b):
            orig=result["comparisons"][b if a=="benefit" else a][r]
            require(count["wins"]==orig["wins" if a=="benefit" else "losses"] and
                    count["losses"]==orig["losses" if a=="benefit" else "wins"],"discordance")
        out.append(dict(profile=profile,left=a,right=b,regime=r,**count,
                        delta_pp=100*(count["wins"]-count["losses"])/count["n"]))
    effects={}
    for a,b in pairs:
        values=[x for x in out if x["left"]==a and x["right"]==b and x["regime"] in MAIN]
        require(len(values)==4,"primary cells")
        gain=sum(x["delta_pp"] for x in values)/4
        require(abs(gain/2-result["primary_joint_pct"][a]+result["primary_joint_pct"][b])<1e-10,
                "joint identity")
        effects[a+" - "+b]=dict(receiver_delta_pp=gain,joint_delta_pp=gain/2,
             raw={k:sum(v[k] for v in values) for k in values[0] if isinstance(values[0][k],int)})
    return out,dict(primary=effects,full_episodes=by_failure,report=sha(path),
                    verified_recipient_records=total)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    start=time.monotonic()
    space(True)
    table=[]
    findings=dict(schema="parallax/path-diagnostics-v1",program=sha(Path(__file__)),
       scope="Descriptive contrasts selected after scoring. Primary effects have equal regime weights. "
             "Raw counts sum the four strata without reweighting. Full episodes use every condition. "
             "The occurrence of a probe, rejection or block can depend on the trajectory.")
    for profile in ("confirm","replication"):
        out,info=rows(profile)
        findings[profile]=info
        table.extend(out)
        print(profile,info["verified_recipient_records"],"verified records",len(out),"paired contrasts",
              flush=True)
    f=io.StringIO(newline="")
    writer=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    p=REPORTS/"decision-paths.csv"
    q=REPORTS/"decision-paths.json"
    if p.exists():
        require(p.read_bytes()==f.getvalue().encode(),"changed path table")
    if q.exists():
        require(load(q)==findings,"changed path diagnostics")
    if args.write:
        atomic(p,f.getvalue())
        dump(q,findings)
        mark("python -B tools/decision_paths.py --write",start,[p,q],"python -B tools/provenance.py",
             "Post-score path comparisons. Zero changes to methods, inputs or endpoints.")


if __name__=="__main__":
    main()
