"""Timestamped internal freeze. Only input identities and progress are public during execution."""
from __future__ import annotations
import json
from pathlib import Path
import secrets
import time
import zipfile

from .io import (ROOT,RUNS,REPORTS,SCHEMA,MANIFEST,APEX,CORE,verify,environment,
                 space,digest,canonical,filehash,dump,read,atomic,mark,timestamp)
from .jobs import program,verified
from .partition import records,generate_groups,cohort
from .worlds import PRIMARY,conditions
from .statistics import ENDPOINTS,ALPHA,TOL
from .audit import independent

FREEZE=RUNS/"freeze"
FILES=("__init__","io","packet","adapters","evidence","worlds","partition","memory","selector",
       "controls","runner","jobs","paired","suite","trial","learning","training","audit","statistics",
       "protocol","power","campaign","development","reference","scoring")


def source_files():
    return ([ROOT/"parallax"/(name+".py") for name in FILES]+
            list((ROOT/"configs").glob("*.json"))+list((ROOT/"models").glob("*.px"))+
            [ROOT/"requirements.txt"]+list((ROOT/"upstream").glob("*/subset.json")))


def inputs():
    return program([RUNS/p/"groups.json" for p in ("smoke","profile","development")]+
         [RUNS/"fixtures.json",RUNS/"development"/"donors.json"]+
         [REPORTS/p for p in ("before-training.json","power.json","selection-design.json","training.json")]+
         [p for p in (RUNS/"development").glob("*/complete.json")])


def check_recipe(cfg):
    if not (tuple(cfg["test_family"])==ENDPOINTS and tuple(cfg["primary"])==PRIMARY and
            tuple(cfg["strict_lower_thresholds_pp"])==TOL and
            cfg["effect_floors_pp"]==[5,3,None,None,None,None] and cfg["weights"]==[.25]*4 and
            cfg["bootstrap"]["alpha"]/cfg["bootstrap"]["family_size"]==ALPHA
            and cfg["bootstrap"]["draws"]==50000):
        raise ValueError("unexpected decision rule")
    for x in (cfg,cfg["replication"]):
        s=x["design"]
        if x["groups"]!=s["ordinary"]+s["healthy"]+(s["row"]+s["column"])*s["repeats"]:
            raise ValueError("count mismatch")
        if not {cfg[k] for k in ("C","B","L")}<=set(x["methods"]) or len(x["methods"])!=len(set(x["methods"])):
            raise ValueError("incomplete method set")
    chosen=read(REPORTS/"development.json")["selected"]
    if any(cfg[k]!=chosen[k] for k in ("C","L","B")):
        raise ValueError("ineligible selection")
    if cfg["train_seeds"]!=read(REPORTS/"training.json")["seeds"]:
        raise ValueError("seed mismatch")
    if read(REPORTS/"development-audit.json")["engineering_exceptions"]:
        raise ValueError("resolve engineering failures before locking")


def freeze(path):
    start=time.monotonic()
    cfg=read(path)
    check_recipe(cfg)
    verify()
    space(True)
    if (FREEZE/"protocol.json").exists():
        existing=verify_lock()
        if existing["config"]!=cfg:
            raise ValueError("refusing to replace a freeze")
        print("Existing lock",existing["digest"])
        return existing
    if (RUNS/"confirm").exists() or (RUNS/"replication").exists():
        raise ValueError("test material predates lock")
    if cfg!=read(ROOT/"configs"/"confirm.json"):
        raise ValueError("only the designated recipe can be frozen")
    files=source_files()
    sources=program(files)
    code=digest(canonical(sources))
    FREEZE.mkdir(exist_ok=True)
    archive=FREEZE/f"source-{code}.zip"
    if not archive.exists():
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(sources):
                z.writestr(zipfile.ZipInfo(rel,(2000,1,1,0,0,0)),(ROOT/rel).read_bytes(),
                           compress_type=zipfile.ZIP_DEFLATED)
    seed=secrets.randbits(61)
    provenance=inputs()
    eligible=read(REPORTS/"development.json")["selected"]
    body=dict(schema=SCHEMA,scope="internal freeze, single checkpoint",timestamp=timestamp(),
          code=code,sources=sources,archive_sha256=filehash(archive),generator=sources["parallax/partition.py"],
          source_map_generator=sources["parallax/worlds.py"],pilot=MANIFEST,apex=APEX,core=CORE,
          environment=environment(),config=cfg,selection=eligible,inputs=provenance,seed=seed,
          seed_commitment=digest(canonical([seed,code,cfg["design"]])),
          streams=["source","recipient","structural","ordinary","events","message permutation",
                   "feature bootstrap","paired cluster bootstrap"])
    body["digest"]=digest(canonical(body))
    path=dump(FREEZE/"protocol.json",body)
    atomic(FREEZE/"protocol.sha256",filehash(path)+"  protocol.json\n")
    mark("python -m parallax freeze --config configs/confirm.json",start,
         [path,FREEZE/"protocol.sha256",archive],
         "python -m parallax run --profile confirm --frozen --resume --workers 3",
         "Internal commitment only. No selected-test changes after this point.")
    print("Internal lock",body["digest"],"source",code)
    return body


def verify_lock():
    verify()
    path=FREEZE/"protocol.json"
    body=read(path)
    identity=body.pop("digest")
    if digest(canonical(body))!=identity or filehash(path)!=(FREEZE/"protocol.sha256").read_text().split()[0]:
        raise ValueError("lock digest drift")
    if (program(source_files())!=body["sources"] or body["inputs"]!=inputs()
        or digest(canonical(body["sources"]))!=body["code"]):
        raise ValueError("code, fitted model, or development input drift")
    archive=FREEZE/f"source-{body['code']}.zip"
    if filehash(archive)!=body["archive_sha256"]:
        raise ValueError("archive changed")
    with zipfile.ZipFile(archive) as z:
        if {name:digest(z.read(name)) for name in z.namelist()}!=body["sources"]:
            raise ValueError("snapshot contents")
    cfg=body["config"]
    if digest(canonical([body["seed"],body["code"],cfg["design"]]))!=body["seed_commitment"]:
        raise ValueError("cohort seed changed")
    body["digest"]=identity
    return body


def recipe(profile,lock=None):
    if profile not in ("confirm","replication"):
        raise ValueError(profile)
    body=lock or verify_lock()
    cfg=body["config"]
    is_rep=profile=="replication"
    part=cfg["replication"] if is_rep else cfg
    return dict(digest=body["digest"],groups=part["groups"],methods=part["methods"],
           spec=dict(**part["design"],seed=part["seed"] if is_rep else body["seed"]),
           models=part["models"],draws=part["draws"] if is_rep else cfg["bootstrap"]["draws"],
           seed=part["bootstrap_seed"] if is_rep else cfg["bootstrap"]["seed"],shard=cfg["shard"],
           C=cfg["C"],L=cfg["L"],B=cfg["B"])


def checked_groups(profile,rec):
    data=read(RUNS/profile/"groups.json")
    if data["spec"]!=rec["spec"] or len(data["groups"])!=rec["groups"]:
        raise ValueError("wrong cohort")
    expected_count=sum(len(conditions(g)) for g in data["groups"])*len(rec["methods"])
    return data["groups"],expected_count


def verify_coverage(profile,regenerate=False):
    rec=recipe(profile)
    dest=RUNS/profile
    groups,expected_count=checked_groups(profile,rec)
    if regenerate and generate_groups(profile,rec["spec"])!=read(dest/"groups.json"):
        raise ValueError("cohort is not the exact committed generation")
    for stage_name,n in (("sender",len(groups)),("locked",expected_count)):
        f=dest/stage_name
        config=read(f/"config.json")
        header=read(f/"complete.json")
        if (header["count"]!=n or header["exceptions"] or config["lock"]!=rec["digest"]
            or config["groups"]!=digest(canonical(groups)) or config["profile"]!=profile):
            raise ValueError("coverage or engine failure")
        if stage_name=="locked" and (config["methods"]!=rec["methods"] or
            config["fallback"]!=rec["L"] or not config["extra"]):
            raise ValueError("treatment roster")
        if len(list(f.glob("*.ok")))!=len(header["shards"]) or len(list(f.glob("*.jsonl.gz")))!=len(header["shards"]):
            raise ValueError("missing or extra shards")
        if any(f.glob("*.failure.json")):
            raise ValueError("investigate failed run")
    return rec,expected_count


def audit_locked(profile):
    start=time.monotonic()
    rec,n=verify_coverage(profile,regenerate=True)
    result=independent(profile,rec,publish=False)
    if result["episodes"]!=n or result["engineering_exceptions"]:
        raise ValueError("coverage mismatch")
    result["lock"]=rec["digest"]
    path=REPORTS/f"{profile}-audit.json"
    if path.exists():
        # The immutable receipt stores first verification time only.
        existing=read(path)
        result["seconds"]=existing["seconds"]
        if existing!=result:
            raise ValueError("audit result changed")
    else:
        dump(path,result)
    mark(f"python -m parallax audit --profile {profile}",start,[path],
         f"python -m parallax report --profile {profile}",
         "Independent scorer checked full physics and coverage. Effects can now be computed.")
    print("Audited",n,"rows and",result["groups"],"donors")


def run_locked(profile,workers,resume):
    from .jobs import senders
    from .suite import run
    from .learning import decode_artifact
    start=time.monotonic()
    lock=verify_lock()
    rec=recipe(profile,lock)
    if environment()!=lock["environment"]:
        raise ValueError("use the original locked environment to resume")
    if profile=="replication" and not (REPORTS/"confirm-results.json").exists():
        raise ValueError("score the primary outcome first")
    dest=RUNS/profile
    if dest.exists() and not resume:
        raise ValueError("use --resume with the same sealed configuration")
    space(True)
    groups=cohort(profile,rec["spec"])
    receipt=dest/"cohort.seal"
    record=dict(lock=rec["digest"],groups=filehash(dest/"groups.json"))
    if receipt.exists():
        if read(receipt)!=record:
            raise ValueError("cohort changed on resume")
    else:
        dump(receipt,record)
    donors=senders(profile,groups,rec["spec"]["seed"],workers,lock=rec["digest"])
    models={m:decode_artifact((ROOT/"models"/(m+".px")).read_bytes()) for m in rec["models"]}
    run(profile,"locked",groups,donors,rec["methods"],workers,rec["L"],models,rec["digest"],rec["shard"])
    verify_coverage(profile)
    mark(f"python -m parallax run --profile {profile} --frozen --resume --workers {workers}",start,
         [dest/"groups.json",receipt,dest/"donors.json",dest/"sender"/"complete.json",
          dest/"locked"/"complete.json"],f"python -m parallax audit --profile {profile}",
         "Closed to scoring until all checks pass.")
