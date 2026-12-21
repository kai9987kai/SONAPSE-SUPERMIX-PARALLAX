"""Cold start in a new tree, including new models if requested. Never run a second holdout."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (RUNS, REPORTS, PILOT, filehash, read, dump, verify, canonical,
                         digest, space, mark, timestamp, environment, FLOOR)
from parallax.protocol import verify_lock
from parallax.jobs import verified


def initialise(base):
    verify_lock()
    if base.exists():
        raise FileExistsError("choose a new directory")
    if not base.parent.is_dir():
        raise FileNotFoundError("choose an existing parent")
    if shutil.disk_usage(base.parent).free<FLOOR+200_000_000:
        raise OSError("insufficient capacity for an isolated run")
    destination=base/"v1"
    for folder in [PILOT,*[ROOT/s for s in ("parallax","tools","tests","configs","studio",
                                             "native","upstream","supplement")]]:
        if base.is_relative_to(folder):
            raise ValueError("scratch inside a source directory")
    base.mkdir()
    for directory in ("reports","models","runs"):
        (destination/directory).mkdir(parents=True)
    identity=verify()
    for rel in [*identity["checksums"],"SHA256SUMS"]:
        path=base/"PARALLAX"/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(PILOT/rel,path)
    verify(base/"PARALLAX")
    sources={}
    for name in ("parallax","tools","tests","configs","studio","native","upstream","supplement"):
        for p in (ROOT/name).rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and p.name!="index.html":
                sources[p.relative_to(ROOT).as_posix()]=filehash(p)
    for rel in ["requirements.txt","reports/selection-design.json"]:
        sources[rel]=filehash(ROOT/rel)
    for rel,sha in sources.items():
        path=destination/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/rel,path)
        if filehash(path)!=sha:
            raise ValueError("copy mismatch "+rel)
    return destination,sources


def series(root):
    h=hashlib.sha256()
    n=0
    for r in verified(root):
        h.update(canonical(r)+b"\n")
        n+=1
    return {"count":n,"raw_sha256":h.hexdigest()}


def execute(destination,sources,until,workers):
    receipt=dict(schema="parallax/rebuild-v1",started=timestamp(),environment=environment(),
                through=until,workers=workers,source_map=digest(canonical(sources)),
                cold_start=True,initial_models=0,initial_groups=0,tools_sha256=filehash(Path(__file__)),
                commands=[],exact_files={},logical_rows={},matched=False)
    path=destination/"rebuild.json"
    def run(args):
        t=time.monotonic()
        cmd=[sys.executable,"-B","-u","-m","parallax",*args.split()]
        env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1"}
        env.pop("PARALLAX_PILOT",None)
        env.pop("PYTHONPATH",None)
        print("Cold rebuild",args,flush=True)
        p=subprocess.run(cmd,cwd=destination,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        print(p.stdout.decode("utf8",errors="replace")[-320:],flush=True)
        receipt["commands"].append(dict(args=cmd[1:],elapsed_s=round(time.monotonic()-t,3),
                                        stdout_sha256=digest(p.stdout),returncode=p.returncode))
        dump(path,receipt)
        p.check_returncode()

    def compare(name):
        original=ROOT/name
        sha=filehash(original)
        if filehash(destination/name)!=sha:
            raise ValueError("cold rebuild different "+name)
        receipt["exact_files"][name]=sha

    def compare_rows(profile):
        compare("runs/"+profile+"/groups.json")
        compare("runs/"+profile+"/donors.json")
        for stage in sorted((RUNS/profile).glob("*/complete.json")):
            rel=stage.parent.relative_to(ROOT).as_posix()
            a,b=series(ROOT/rel),series(destination/rel)
            if a!=b:
                for i,(x,y) in enumerate(zip(verified(ROOT/rel),verified(destination/rel),strict=True)):
                    if x!=y:
                        raise ValueError(f"first difference {rel} row {i} "+
                                      str([k for k in set(x)|set(y) if x.get(k)!=y.get(k)]))
                raise ValueError("raw rows differ "+rel)
            receipt["logical_rows"][rel]=a
        dump(path,receipt)
        print("Matched all",profile,"cases",flush=True)

    run("doctor --pilot ../PARALLAX")
    for panel,number in (("stress",26),("twins",19)):
        run(f"replay --panel {panel} --case {number} --both")
        for item in ("audit","policy","summary"):
            compare(f"runs/replays/{panel}-{number}/{item}.json")
    run("run --profile smoke")
    run("audit --profile smoke")
    compare("runs/fixtures.json")
    compare_rows("smoke")
    if until=="development":
        run("run --profile profile --groups 128")
        run("audit --profile profile")
        compare_rows("profile")
        run(f"run --profile development --groups 512 --through external --workers {workers}")
        run(f"mechanism --workers {workers}")
        run("analyse --profile development")
        compare("reports/before-training.json")
        run("headroom")
        run(f"train --workers {workers}")
        run("analyse --profile development")
        run("power")
        compare_rows("development")
        for item in ("development.json","development.csv","power.json"):
            compare("reports/"+item)
        for model in sorted((ROOT/"models").glob("*.px")):
            compare("models/"+model.name)
        for item in ("training.json","headroom.json"):
            a,b=[read(p/"reports"/item) for p in (ROOT,destination)]
            for k in ("seconds","fit_seconds"):
                a.pop(k,None)
                b.pop(k,None)
            if a!=b:
                raise ValueError("trained model provenance differs "+item)
        receipt["training_shards"]=len(read(destination/"reports/headroom.json")["shards"])
    verify(destination.parent/"PARALLAX")
    verify_lock()
    receipt.update(matched=True,ended=timestamp())
    dump(path,receipt)
    return receipt


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--until",choices=("smoke","development"),default="smoke")
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=1)
    cli.add_argument("--dest",type=Path,help="keep this new work tree for inspection")
    cli.add_argument("--init-only",action="store_true",help="only create a new work tree")
    cli.add_argument("--record",action="store_true",help="save a receipt to the invoking reports")
    args=cli.parse_args()
    t=time.monotonic()
    space(True)
    if args.init_only and (not args.dest or args.record):
        cli.error("--init-only requires --dest and no --record")
    temp=None
    if args.dest:
        base=args.dest.resolve()
    else:
        (ROOT/".build").mkdir(exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=ROOT/".build")
        base=Path(temp.name)/"work"
    try:
        tree,sources=initialise(base)
        print("New source-only tree",tree,flush=True)
        if args.init_only:
            return
        result=execute(tree,sources,args.until,args.workers)
        print("Cold rebuild passed",args.until,len(result["exact_files"]),"files,",
               sum(r["count"] for r in result["logical_rows"].values()),"canonical rows")
        if args.record:
            out=dump(REPORTS/f"rebuild-{args.until}.json",result)
            command="python tools/rebuild.py "+" ".join(sys.argv[1:])
            mark(command,t,[out],"python tools/provenance.py",
                 "Internal reproducibility check. All test partitions were excluded from the new work tree.")
    finally:
        if temp is not None:
            temp.cleanup()


if __name__=="__main__":
    main()
