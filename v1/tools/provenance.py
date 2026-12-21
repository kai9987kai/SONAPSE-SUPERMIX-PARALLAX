"""Create or verify a deterministic source inventory. No network or VCS needed."""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (PILOT, RUNS, REPORTS, read, dump, verify, digest, canonical, filehash)
from parallax.protocol import verify_lock

MANIFEST=ROOT/"SOURCE_MANIFEST.json"


def pin(path):
    return {"bytes":path.stat().st_size,"sha256":filehash(path)}


def verify_subset(index):
    folder=index.parent
    result=[]
    seen=set()
    for record in read(index):
        rel=record["path"]
        path=(folder/rel).resolve()
        if (not path.is_relative_to(folder) or rel in seen or
                path.relative_to(folder).as_posix()!=rel):
            raise ValueError(f"bad subset name {rel}")
        seen.add(rel)
        data=path.read_bytes()
        blob=hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()
        if (blob,len(data),digest(data))!=(record["git_blob"],record["size"],record["sha256"]):
            raise ValueError(f"source drift in {rel}")
        result.append(record)
    extra={x.relative_to(folder).as_posix() for x in folder.rglob("*") if
           x.is_file() and x!=index and "__pycache__" not in x.parts}-seen
    if extra:
        raise ValueError("unstated vendor files "+str(extra))
    return dict(index=pin(index),files=result)


def inventory():
    identity=verify()
    lock=verify_lock()
    for p in ("apex/__init__.py","ascent/__init__.py"):
        if (PILOT/p).read_bytes()!=b"":
            raise ValueError("empty package file expected")
    sources=read(PILOT/"SOURCES.json")
    indices=[*sorted((ROOT/"upstream").glob("*/subset.json"),key=lambda p:p.as_posix()),
             ROOT/"supplement"/"axiom"/"source-index.json"]
    vendors={p.relative_to(ROOT).as_posix():verify_subset(p) for p in indices}
    mask=read(REPORTS/"selection-design.json")
    if mask["sha256"]!=filehash(ROOT/"configs/development.json"):
        raise ValueError("different selection rule")
    files=[p for d in ("configs","export","models","native","parallax","studio","supplement",
                       "tests","tools","upstream") for p in (ROOT/d).rglob("*")
           if p.is_file() and "__pycache__" not in p.parts and
           (d!="upstream" or p.parent==ROOT/d) and
           (d!="supplement" or p.parent==ROOT/d) and p.name!="index.html"]
    files.append(ROOT/"requirements.txt")
    current={p.relative_to(ROOT).as_posix():pin(p) for p in files}
    for rel,sha in lock["sources"].items():
        if rel in current and current[rel]["sha256"]!=sha:
            raise ValueError("primary changed "+rel)
    return dict(schema="parallax/source-v1",
        scope="Baseline fixture, vendored source and data, frozen experiment and supporting implementation. See the archive checksum list for evidence and rendered files.",
        fixture=dict(directory="../PARALLAX",**identity,upstream=sources,
          assembly=read(REPORTS/"assembly.json")["origin"]),
        vendors=vendors,local_files=current,freeze=dict(
          body=lock["digest"],timestamp=lock["timestamp"],candidate=lock["config"]["C"],
          comparator=lock["config"]["B"],local=lock["config"]["L"],
          selection_design=pin(REPORTS/"selection-design.json"),
          protocol=pin(RUNS/"freeze/protocol.json"),source_map=lock["code"],
          archive_sha256=lock["archive_sha256"],seed_commitment=lock["seed_commitment"],
          files=lock["sources"],inputs=lock["inputs"]))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true",help="build SOURCE_MANIFEST.json from the checked files")
    cli.add_argument("--inspect",action="store_true",help="validate source inputs without comparing a release")
    args=cli.parse_args()
    data=inventory()
    if args.write:
        dump(MANIFEST,data)
    elif not args.inspect and read(MANIFEST)!=data:
        raise ValueError("source inventory differs from release")
    print("pilot 33/33, Git blobs",data["fixture"]["git_blobs"],
          "additional vendor files",sum(len(v["files"]) for v in data["vendors"].values()),
          "local files",len(data["local_files"]),"freeze",data["freeze"]["body"])


if __name__=="__main__":
    main()
