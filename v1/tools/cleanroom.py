"""Rebuild the archive and rerun its first commands in an isolated, offline work tree.

Outputs a detached receipt to avoid making the release checksum depend on itself.
"""
from __future__ import annotations
import argparse
import base64
import collections
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import venv

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.release import ARCHIVE, require, validate
from parallax.io import (atomic, dump, space, digest, filehash, timestamp, read, canonical,
                         FLOOR,MAX_BYTES)


def environment_at(target):
    """Use the verified installed wheel payload without a network or user-site access."""
    require(sys.version_info[:2]==(3,12),"activate Python 3.12")
    dist=importlib.metadata.distribution("numpy")
    require(dist.version=="2.3.5","use the locked NumPy environment for this command")
    builder=venv.EnvBuilder(with_pip=False,system_site_packages=False)
    builder.create(target)
    py=target/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    site=target/("Lib/site-packages" if os.name=="nt" else "lib/python3.12/site-packages")
    require(site.is_dir(),"new site-packages directory")
    inventory={}
    for key in dist.files:
        # Console launchers are unrelated to the imported numerical runtime.
        if (key.parts[0] not in ("numpy","numpy.libs","numpy-2.3.5.dist-info") or
             key.suffix==".pyc" or "__pycache__" in key.parts):
            continue
        src=dist.locate_file(key)
        out=(site/key).resolve()
        require(out.is_relative_to(site.resolve()),"invalid wheel file")
        data=src.read_bytes()
        h=hashlib.sha256(data)
        if key.hash:
            require(key.hash.mode=="sha256" and key.size==len(data) and
                    key.hash.value==base64.urlsafe_b64encode(h.digest()).decode().rstrip("="),
                    "NumPy file differs from RECORD "+str(key))
        else:
            require(key.name=="RECORD","unrecorded file")
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open("xb") as dest:
            dest.write(data)
        inventory[key.as_posix()]=h.hexdigest()
    return py,dict(version=dist.version,payload_files=len(inventory),wheel_record_verified=True,
            inventory=digest(canonical(inventory)),origin="local installed NumPy, no scripts or bytecode")


def fingerprints(base):
    return {p.relative_to(base).as_posix():filehash(p) for name in ("PARALLAX","v1")
            for p in (base/name).rglob("*") if p.is_file() and
            p.relative_to(base/name).parts[0] not in (".build","dist",".venv","__pycache__")}


def check(preview=False,include_raw=False):
    budget=space(True)
    require(budget["free_bytes"]>FLOOR+480_000_000,"reserve for extraction checks")
    arch=ROOT/".build/preview.zip" if preview else ARCHIVE
    details=validate(arch)
    require(budget["project_bytes"]+details["unpacked_bytes"]+details["bytes"]+
            85_000_000<MAX_BYTES,"allow space for verification")
    dest=arch.parent/("preview-validation.json" if preview else "verification.json")
    initial=time.monotonic()
    result=dict(schema="parallax/archive-verification-v1",started=timestamp(),source=details,
                preview=preview,program=filehash(__file__),commands=[],passed=False)
    scratch=ROOT/".build"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch,prefix="qa") as tmp:
        base=Path(tmp)
        py,package=environment_at(base/"py")
        result["numpy"]=package
        sandbox=base/"tree"
        require(validate(arch,sandbox)==details,"extractor changed")
        before=fingerprints(sandbox)
        require(len(before)==details["indexed_files"],"unexplained files on extraction")
        folder=sandbox/"v1"
        env={**os.environ,"PYTHONUTF8":"1","PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1",
             "VIRTUAL_ENV":str(base/"py"),"PATH":str(py.parent)+os.pathsep+os.environ["PATH"]}
        for var in ("PYTHONHOME","PYTHONPATH","PARALLAX_PILOT"):
            env.pop(var,None)
        def run(args):
            start=time.monotonic()
            cmd=["-B","-u",*args.split()]
            print("Clean tree",args,flush=True)
            p=subprocess.run([str(py),*cmd],cwd=folder,env=env,stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
            rec=dict(args=cmd,returncode=p.returncode,elapsed_s=round(time.monotonic()-start,3),
                     stdout_sha256=digest(p.stdout))
            if "unittest" in args:
                import re
                line=re.search(rb"Ran (\d+) tests? in",p.stdout)
                require(line and b"\nOK" in p.stdout,"test summary missing "+p.stdout[-900:].decode(errors="replace"))
                rec["tests"]=int(line[1])
            result["commands"].append(rec)
            dump(dest,result)
            if p.returncode:
                print(p.stdout.decode("utf8",errors="replace")[-2200:])
                raise RuntimeError("clean command failed "+args)
            space()
            return p.stdout
        run("-m parallax doctor --pilot ../PARALLAX")
        run("tools/provenance.py --inspect" if preview else "tools/provenance.py")
        run("tools/receipts.py --development" if preview else "tools/receipts.py")
        run("tools/release.py --preview" if preview else "tools/release.py")
        copy=folder/(".build/preview.zip" if preview else "dist/PARALLAX-v1.zip")
        require(filehash(copy)==details["sha256"],"different archive after rebuild")
        result["archive_rebuilt_identically"]=True
        run("-m unittest discover -s tests -v")
        run("tools/rebuild.py --until smoke")
        if not preview:
            for profile in ("confirm","replication"):
                run("-m parallax audit --profile "+profile)
                run("-m parallax report --profile "+profile)
                run("tools/independent_score.py --profile "+profile)
                if include_raw:
                    run("tools/recheck.py --profile "+profile)
            run("tools/secondary_score.py")
            run("tools/decision_paths.py")
            run("tools/check_tables.py")
            run("tools/verify_replays.py")
            run("tools/verify_timing.py")
            run("tools/portable.py --vectors-only")
            if os.name=="nt" and (shutil.which("clang") or Path(r"C:\Program Files\LLVM\bin\clang.exe").exists()):
                run("tools/portable.py")
            run("-m parallax studio")
        after=fingerprints(sandbox)
        changes=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
        allowed={"v1/STATUS.md","v1/runs/ledger.jsonl"} if not preview else set()
        require(set(changes)<=allowed,"unexpected evidence changes "+repr(changes[:12]))
        result.update(changed_during_verification=changes,unchanged_files=len(after)-len(changes),
                      original_pilot_files=sum(p.startswith("PARALLAX/") for p in after),
                      evidence_hashes="Matched all released output bytes. Changes limited to the extracted journal and progress page.",
                      passed=True)
    result.update(end=timestamp(),elapsed_s=round(time.monotonic()-initial,3),after_cleanup=space(True))
    dump(dest,result)
    print("Clean extraction and verification passed",result["unchanged_files"],"unchanged files",
          result["elapsed_s"],"seconds",flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--preview",action="store_true",help="exercise a development-only package")
    cli.add_argument("--include-raw",action="store_true",help="also regenerate a stratified sample from each test cohort")
    args=cli.parse_args()
    check(args.preview,args.include_raw)
