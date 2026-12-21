"""Verify all current journal outputs, stage identities, raw payloads and source commitments.

The journal is append-only. A later entry can explicitly supersede a report or its timing.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (RUNS,REPORTS,read,verify,dump,filehash,digest,canonical,
                         space,atomic,SCHEMA)
from parallax.protocol import verify_lock
from parallax.jobs import valid

PROFILES=("smoke","profile","development","confirm","replication")


def check(value,issue):
    if not value:
        raise ValueError(issue)


def previous():
    """Recover prior content only when its original journal hash agrees exactly."""
    versions=defaultdict(list)
    for line in (RUNS/"ledger.jsonl").read_bytes().splitlines():
        for rel,sha in json.loads(line)["outputs"].items():
            versions[rel].append(sha)
    old=read(REPORTS/"development.json")
    old["selected"]=read(REPORTS/"before-training.json")
    learned=set(read(RUNS/"development/learned/config.json")["methods"])
    for k in ("all_rates","validation"):
        for name in learned:
            old[k].pop(name)
    csv=(REPORTS/"development.csv").read_bytes().splitlines(keepends=True)
    before=b"".join(line for line in csv if line.split(b",",1)[0].decode() not in learned)
    native=read(ROOT/"export/c99/manifest.json")
    for name in ("parallax.c","parallax.h"):
        native[name]=filehash(RUNS/"native-byte/native"/name)
    old_files={"reports/development.json":old,"reports/development.csv":before,
               "export/c99/manifest.json":native}
    for rel,content in old_files.items():
        data=content if isinstance(content,bytes) else (json.dumps(content,sort_keys=True,
            indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()
        check(versions[rel][0]==digest(data),"historical version could not be verified "+rel)
        out=RUNS/"history"/rel
        if out.exists():
            check(out.read_bytes()==data,"different historical version")
        else:
            atomic(out,data)
        print("Recovered exact prior report",rel,digest(data))


def journal():
    entries=(RUNS/"ledger.jsonl").read_bytes().splitlines(keepends=True)
    stamps=defaultdict(list)
    floor=[]
    for n,line in enumerate(entries,1):
        x=json.loads(line)
        check(x["schema"]==SCHEMA and x["status"]=="complete" and
              x["free_bytes"]>=x["floor"]>=15_000_000_000,"journal status "+str(n))
        floor.append(x["free_bytes"])
        for rel,sha in x["outputs"].items():
            check((ROOT/rel).resolve().is_relative_to(ROOT),"unsafe journal path")
            stamps[rel].append((n,sha))
    previous_versions=[]
    for rel,v in stamps.items():
        current=filehash(ROOT/rel)
        check(current==v[-1][1],"current output changed "+rel)
        for i,h in v[:-1]:
            if current==h:
                continue
            stored=next((p.relative_to(ROOT).as_posix() for p in
                 (RUNS/"history"/rel,RUNS/"native-byte"/rel) if p.exists() and filehash(p)==h),None)
            previous_versions.append(dict(path=rel,journal_line=i,superseded_by=v[-1][0],
                                           prior_sha256=h,verified_copy=stored))
    return dict(entries=len(entries),sha256=digest(b"".join(entries)),latest_verified=len(stamps),
                minimum_recorded_free_bytes=min(floor),historical_replacements=previous_versions)


def summary(folder):
    cfg=read(folder/"config.json")
    seal=read(folder/"complete.json")
    key=digest(canonical(cfg))
    check(seal["key"]==key and not seal["exceptions"],"unsealed "+str(folder))
    check(len(seal["shards"])==cfg["shards"]==len(list(folder.glob("*.ok")))==
          len(list(folder.glob("*.jsonl.gz"))),"incomplete "+str(folder))
    for name,h in cfg.get("engine",cfg.get("inputs",{})).items():
        check(filehash(ROOT/name)==h,"code drift "+name)
    n=used=0
    for i,sha in enumerate(seal["shards"]):
        p=folder/f"{i:05d}.ok"
        check(filehash(p)==sha and valid(folder,i,key),"changed shard")
        info=read(p)
        check((folder/f"{i:05d}.jsonl.gz").stat().st_size==info["size"],"shard length")
        used+=info["size"]
        n+=info["count"]
    check((used,n)==(seal["bytes"],seal["count"]),"size or count mismatch")
    fields=("count","bytes","cpu_s","worker_s","start","end","last_wall_s","workers_last","exceptions")
    return dict({k:seal[k] for k in fields},config_sha256=filehash(folder/"config.json"),
         completion_sha256=filehash(folder/"complete.json"),shards=len(seal["shards"]))


def campaign(profile):
    folder=RUNS/profile
    layers={p.parent.name:summary(p.parent) for p in sorted(folder.glob("*/complete.json"))}
    check(layers and "sender" in layers,"missing execution "+profile)
    first=min(v["start"] for v in layers.values())
    last=max(v["end"] for v in layers.values())
    recipients=sum(v["count"] for k,v in layers.items() if k!="sender")
    a=read(REPORTS/f"{profile}-audit.json")
    check(a["episodes"]==recipients and a["groups"]==layers["sender"]["count"] and
          not a["engineering_exceptions"],"audit coverage "+profile)
    check({k:s["completion_sha256"] for k,s in layers.items()}==a["stage_hashes"],"audit provenance")
    return dict(stages=layers,groups=layers["sender"]["count"],episodes=recipients,
        compressed_bytes=sum(v["bytes"] for v in layers.values()),first=first,last=last,
        start_to_end_s=(datetime.fromisoformat(last)-datetime.fromisoformat(first)).total_seconds(),
        summed_last_wall_s=sum(v["last_wall_s"] for v in layers.values()),
        cpu_s=sum(v["cpu_s"] for v in layers.values()),audit_s=a["seconds"],
        steps=sum(row["steps"] for row in a["costs"].values()),
        gru_calls=sum(row["calls"] for row in a["costs"].values()))


def trace_index(folder):
    idx=read(folder/"index.json")
    for rel,sha in idx["files"].items():
        check(filehash(folder/rel)==sha,"invalid trace "+rel)
    check(len(idx["files"])%2==0,"unpaired audit trace")
    return dict(index=filehash(folder/"index.json"),files=len(idx["files"]),
        first_failures=len(idx.get("failures",idx.get("first_failures",{}))),
        illustrative_cases=len(idx.get("examples",[])))


def native(profile):
    p=RUNS/"native-parity"/profile
    result=read(REPORTS/f"native-paired-{profile}.json")
    params=read(p/"config.json")
    check(result["config"]==filehash(p/"config.json") and result["passed"],"unverified native")
    check(result["full_groups"]==params["groups"] and
          len(result["segments"])==params["shards"]==len(list(p.glob("*.ok"))),"native sample")
    for rel,h in result["source"].items():
        check(filehash(ROOT/rel)==h,"native source "+rel)
    for i,h in enumerate(result["segments"]):
        check(filehash(p/f"{i:04d}.ok")==h,"native segment")
    return {k:result[k] for k in ("full_groups","counts","maxima","worker_seconds","last_wall_seconds")}


def followups(lock):
    result={}
    rec=read(REPORTS/"secondary-verification.json")
    check(rec["lock"]==lock and rec["study_modules_imported"]==0 and
          rec["program"]==filehash(ROOT/"tools/secondary_score.py") and
          rec["reader"]==filehash(ROOT/"tools/independent_score.py"),"secondary recount identity")
    for key,name in (("reverse","reverse"),("exchange","exchange"),("messages","message-controls")):
        check(rec[key]["report"]==filehash(REPORTS/(name+".json")),"secondary recount "+name)
    result["recount"]=filehash(REPORTS/"secondary-verification.json")
    for name in ("reverse","exchange","messages"):
        folder=RUNS/"supplement"/name
        config=read(folder/"config.json")
        check(config["lock"]==lock,"different supplementary parent")
        for rel,h in config["parents"].items():
            check(filehash(REPORTS/rel)==h,"different primary result")
        if name=="exchange":
            for rel,h in config["inputs"].items():
                check(filehash(ROOT/rel)==h,"exchange source drift")
            meta=read(folder/"complete.json")
            check(meta["report"]==filehash(REPORTS/"exchange.json") and
                  not meta["exceptions"],"unverified exchange study")
            report=read(REPORTS/"exchange.json")
            check(report["design"]==filehash(folder/"config.json"),"exchange design mismatch")
            for rel,h in report["receipts"].items():
                check(filehash(folder/rel)==h,"AXIOM payload changed")
            result[name]=meta
        else:
            result[name]=summary(folder)
    for name in ("development","confirm","replication"):
        x=read(REPORTS/f"erasure-{name}.json")
        check(rec["erasure"][name]["report"]==filehash(REPORTS/f"erasure-{name}.json"),
              "erasure recount "+name)
        check(filehash(RUNS/"erasure"/name/"rows.jsonl.gz")==x["payload"] and
              filehash(ROOT/"parallax/erasure.py")==x["source"] and
              filehash(ROOT/"supplement/erasure-plan.json")==x["plan"],"erasure payload")
        result["erasure-"+name]={k:x[k] for k in ("groups","rows","wall_s","payload")}
    return result


def alternate_simulator(profile):
    root=RUNS/"recheck"/(profile+"-all")
    report=read(REPORTS/("recheck-"+profile+"-all.json"))
    config=read(root/"config.json")
    check(filehash(root/"config.json")==report["inputs"] and report["passes"] and
          config["source"]==filehash(ROOT/"tools/recheck.py") and
          config["outcome"]==filehash(REPORTS/(profile+"-results.json")),"alternate simulator seal")
    for name,h in config["stage_seals"].items():
        check(filehash(RUNS/profile/name/"complete.json")==h,"replay parent")
    check(len(report["segments"])==len(list(root.glob("*.ok"))),"extra replay segment")
    ids=[]
    counts=defaultdict(int)
    for name,h in sorted(report["segments"].items()):
        check(filehash(root/name)==h,"replay payload changed")
        item=read(root/name)
        check(item["key"]==digest(canonical(config)),"replay config mismatch")
        ids.extend(item["groups"])
        for k,v in item["counts"].items():
            counts[k]+=v
    check(counts==report["counts"] and ids==config["kept"]==list(range(counts["senders"])),
          "incomplete replay")
    a=read(REPORTS/f"{profile}-audit.json")
    check(counts["senders"]==a["groups"] and counts["receivers"]==a["episodes"] and
          counts["ticks"]==sum(x["steps"] for x in a["costs"].values()) and
          counts["calls"]==sum(x["calls"] for x in a["costs"].values()),"alternate replay cost")
    return {k:v for k,v in report.items() if k!="segments"}


def collect(dev=False):
    lock=verify_lock()
    info=journal()
    data={profile:campaign(profile) for profile in (PROFILES[:3] if dev else PROFILES)}
    frozen=lock["config"]
    nominal=data["profile"]["stages"]
    method_rate=nominal["screen"]["last_wall_s"]/nominal["screen"]["count"]
    cost=nominal["sender"]["last_wall_s"]/nominal["sender"]["count"]
    group=frozen["design"]
    n=(group["ordinary"]*4+group["ordinary"]//4*5+group["healthy"]+
          (group["row"]+group["column"])*group["repeats"])*len(frozen["methods"])
    estimates=dict(frozen_recipient_episodes=n,method_s_per_episode=method_rate,sender_s_per_group=cost,
          single_worker_s=n*method_rate+frozen["groups"]*cost,
          compressed_bytes=round(n*nominal["screen"]["bytes"]/nominal["screen"]["count"]+
                      frozen["groups"]*nominal["sender"]["bytes"]/nominal["sender"]["count"]),
          note="Rescaling of the earlier one-worker profile to the frozen design. The earlier 12-arm estimate is in cost.json. No inference, audit, parity, follow-up, or packaging cost included.")
    profiles=["development"] if dev else ["development","confirm","replication"]
    sweeps={p:native(p) for p in profiles}
    traces={}
    for profile in profiles:
        for name in (profile,profile+"/courier"):
            traces[name]=trace_index(RUNS/"traces"/name)
    for name in ("pilot",) if dev else ("pilot","pilot-final"):
        pilot=read(RUNS/name/"manifest.json")
        check(pilot["csv_matches"]==4 and pilot["unique_tests"]==9 and pilot["inputs"]==verify(),
               "pilot mismatch")
    for name,h in read(ROOT/"export/c99/manifest.json").items():
        check(filehash(ROOT/"export/c99"/name)==h,"export drift")
    if not dev:
        check(n==data["confirm"]["episodes"],"wrong frozen count")
        check(not list(RUNS.rglob("*.failure.json")),"retained engineering failure")
    extra={} if dev else followups(lock["digest"])
    if not dev:
        paths=read(REPORTS/"decision-paths.json")
        check(paths["program"]==filehash(ROOT/"tools/decision_paths.py"),"trajectory checker changed")
        for profile in ("confirm","replication"):
            check(paths[profile]["verified_recipient_records"]==data[profile]["episodes"] and
                  paths[profile]["report"]==filehash(REPORTS/(profile+"-results.json")),
                  "path diagnostics "+profile)
            checks=read(REPORTS/(profile+"-independent.json"))
            check(checks["program"]==filehash(ROOT/"tools/independent_score.py") and
                  checks["study_modules_imported"]==0 and checks["max_abs_bound_error_pp"]<1.e-10,
                  "independent score receipt")
            data[profile]["alternate_simulator"]=alternate_simulator(profile)
    return dict(schema="parallax/receipts-v1",lock=lock["digest"],environment=lock["environment"],
        status="dev" if dev else "all",ledger=info,profiles=data,extrapolated=estimates,native=sweeps,
        exploratory=extra,trace_checks=traces,exceptions=[],
        interpretation="Gross span includes gaps. CPU totals count timed stage workers. Clock times overlap across processes. Historical outputs with a null saved path retain their old digest only. The current version of every referenced output must verify.")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--recover",action="store_true",help="save hash-matched earlier reports")
    cli.add_argument("--development",action="store_true",help="check complete development only")
    cli.add_argument("--write",action="store_true",help="write the final receipt")
    args=cli.parse_args()
    if args.development and args.write:
        cli.error("development inspection never produces a final receipt")
    if args.recover:
        previous()
    report=collect(args.development)
    if args.write:
        dump(REPORTS/"runtime-cost.json",report)
    print("verified",report["ledger"]["latest_verified"],"current journal entries")
    print("historical replacements",len(report["ledger"]["historical_replacements"]))
    for name,d in report["profiles"].items():
        print(name,d["groups"],"senders",d["episodes"],"recipient rows",round(d["cpu_s"],2),"CPU seconds")
    print(report["extrapolated"])


if __name__=="__main__":
    main()
