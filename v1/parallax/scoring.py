"""Reconstruct outcomes and simultaneous bounds without importing a policy."""
from collections import Counter,defaultdict
import csv
import io
import time

from .audit import read_rows,records
from .io import ROOT,REPORTS,RUNS,read,dump,atomic,mark,filehash
from .statistics import Panel,factorial,decision,projections,PRIMARY
from .protocol import verify_coverage


def descriptive(panel,c,l,b):
    result={}
    for field,values in (("topology",("rect","maze")),("family",("column","row"))):
        for label in values:
            rows={}
            for r in sorted(panel.regimes):
                if any(panel.groups[i][field]==label for i in panel.by[c,r]):
                    rows[r]=panel.paired(c,l,r,lambda g:g[field]==label)
            result[label]=rows
    return result


def outcomes(panel,profile,c,l):
    buf=io.StringIO(newline="")
    fields=("method","regime","n","wins","pct","joint_pct","vs_L_wins","vs_L_ties","vs_L_losses",
            "vs_L_delta_pp","steps","hits","probes","blocked_probes","overrides","calls","bytes")
    writer=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    for m,r in sorted(panel.by):
        x=panel.paired(m,l,r)
        writer.writerow(dict(method=m,regime=r,n=x["n"],wins=x["left"],pct=x["left_pct"],
                     joint_pct=x["joint_left_pct"],vs_L_wins=x["wins"],vs_L_ties=x["ties"],
                     vs_L_losses=x["losses"],vs_L_delta_pp=x["delta_pp"],
                     **{k:panel.costs[m,r][k] for k in fields[-7:]}))
    return atomic(REPORTS/f"{profile}-outcomes.csv",buf.getvalue())


def details(profile,panel,c,l):
    """All candidate regressions, mechanisms, and first audit replays. Outcomes unavailable to policy."""
    buf=io.StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(("regime","group","cluster","layout","type","first_divergence","packet",
                     "use","reject","local_mask","divergence_before_id","probe_ticks",
                     "overrides","blocked","recipient_steps","candidate_path"))
    examples={}
    diagnostics=defaultdict(Counter)
    switch=defaultdict(Counter)
    single={}
    for r in read_rows(profile):
        g=r["g"]
        reg=r["r"]
        name=r["m"]
        if name in ("I1","D1"):
            single[g,reg,name[0]]=r
        if name in ("I2","D2"):
            a=single.pop((g,reg,name[0]))
            for cell in (name+"_"+reg,name+"_all"):
                obj=switch[cell]
                obj.update(n=1,rejected_after_use=int(a["reject"]>=0 and a["first"]>=0),
                    changed_decisions=int(a["path"]!=r["path"]),rescues=int(r["win"]>a["win"]),
                    losses=int(r["win"]<a["win"]),extra_calls=r["calls"]-a["calls"])
        if name!=c:
            continue
        delta=r["win"]-panel.by[l,reg][g]
        label={1:"rescue",0:"tie",-1:"loss"}[delta]
        if delta or r["first_L"]>=0:
            examples.setdefault(reg+"_"+label,g)
        if not r["win"]:
            examples.setdefault(reg+"_first_failure",g)
        if delta:
            writer.writerow([reg,g,panel.groups[g]["cluster"],panel.groups[g]["topology"],
                    label,r["first_L"],r["packet"],r["first"],r["reject"],r["found"],
                    r["before_id"],r["probe_ticks"],r["overrides"],r["hits"],r["steps"],r["path"]])
        d=diagnostics[reg]
        d.update(n=1,diverged=int(r["first_L"]>=0),advice_used=int(r["first"]>=0),
                 first_change_before_id=int(r["before_id"]>=0),any_probe=int(r["probes"]>0),
                 lost_after_probe=int(delta<0 and r["probes"]>0),
                 lost_without_probe=int(delta<0 and not r["probes"]),
                 never_revoked_loss=int(delta<0 and r["reject"]<0),observed_door=r["door_visible"],
                 post_move_reject=int(r["reject"]>0),abstained=int(r["packet"]=="00000000"),
                 common_hits=r["agree_blocked"],common=r["agree"],branch_disagreement=int(r["branch_diff"]>=0))
    if single:
        raise ValueError("unpaired factorial row")
    path=atomic(REPORTS/f"{profile}-discordance.csv",buf.getvalue())
    return path,dict(samples=examples,diagnostics=diagnostics,memory=switch)


def score(profile):
    t=time.monotonic()
    rec,n=verify_coverage(profile)
    audit=read(REPORTS/f"{profile}-audit.json")
    if (audit["episodes"]!=n or audit["lock"]!=rec["digest"] or audit["engineering_exceptions"] or
          any(filehash(RUNS/profile/k/"complete.json")!=v for k,v in audit["stage_hashes"].items())):
        raise ValueError("a clean independent audit is required first")
    groups=records(profile)
    panel=Panel(groups,read_rows(profile))
    c,l,b=(rec[k] for k in ("C","L","B"))
    if panel.methods!=set(rec["methods"]):
        raise ValueError("roster mismatch")
    test=decision(panel,c,l,b,rec["draws"],rec["seed"])
    test.update(lock=rec["digest"],profile=profile,groups=len(groups),episodes=n,
           rates=panel.win_rates(),topology=descriptive(panel,c,l,b),
           factorial=factorial(panel),projections=projections(panel,c,l,b))
    path,details_extra=details(profile,panel,c,l)
    test.update(details_extra)
    test["primary_joint_pct"]={m:sum(panel.paired(m,l,r)["joint_left_pct"] for r in PRIMARY)/4
                              for m in sorted(panel.methods)}
    test["comparisons"]={m:{r:panel.paired(c,m,r) for r in sorted(panel.regimes)}
                          for m in sorted(panel.methods)}
    path2=outcomes(panel,profile,c,l)
    main=REPORTS/f"{profile}-results.json"
    if main.exists() and read(main)!=test:
        raise ValueError("report drift")
    dump(main,test)
    mark(f"python -m parallax report --profile {profile}",t,[main,path,path2],
         "python -m parallax run --profile replication --frozen --resume --workers 3" if profile=="confirm"
         else "python -m parallax export --format c99",
         "No pooled replication. Resource gates are evaluated separately.")
    print({k:(round(v["delta_pp"],4),round(v["lower_pp"],4),v["passed"]) for k,v in test["tests"].items()})
    return test
