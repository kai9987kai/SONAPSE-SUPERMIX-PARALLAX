"""Deterministic release with an internal SHA-256 inventory and a detached digest."""
from __future__ import annotations
import argparse
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (PILOT, ROOT, RUNS, REPORTS, verify, space, read, digest, filehash,
                         atomic, dump, FLOOR)
from parallax.protocol import verify_lock

ARCHIVE=ROOT/"dist"/"PARALLAX-v1.zip"
DIRECTORIES=("configs","export","models","native","parallax","reports","runs",
             "studio","supplement","tests","tools","upstream")
DOCUMENTS=(".gitignore","README.md","STATUS.md","VERDICT.md","NEGATIVE_RESULTS.md",
           "PROTOCOL.md","REPORT.md","UPSTREAM_NOTICES.md","SOURCE_MANIFEST.json",
           "requirements.txt")
INDEX="SHA256SUMS"
IGNORE={"__pycache__",".pytest_cache",".mypy_cache"}
FORBIDDEN={".pyo",".pyc",".part",".tmp",".dll",".lib",".pyd",".so",".exe",".obj",".o",
           ".dylib",".key",".pem",".env",".pfx",".bat",".lnk",".ps1"}
RESERVED={"CON","PRN","AUX","NUL"}|{name+str(i) for name in ("LPT","COM") for i in range(1,10)}


def require(value,why):
    if not value:
        raise ValueError(why)


def safe(name):
    p=PurePosixPath(name)
    require(name and str(p)==name and not p.is_absolute() and
            (name==INDEX or p.parts[0] in {"v1","PARALLAX"}) and
            all(q not in {".",".."} and q.split(".")[0].upper() not in RESERVED and
                q.rstrip(" .")==q for q in p.parts) and
            not any(c in name for c in '\\:*?"<>|\r\n\0'),"unsafe member "+repr(name))
    return p


def inventory(preview=False):
    identity=verify()
    verify_lock()
    source={}
    for rel in sorted([*identity["checksums"],"SHA256SUMS"]):
        source["PARALLAX/"+rel]=PILOT/rel
    for rel in DOCUMENTS:
        p=ROOT/rel
        if preview and not p.exists():
            continue
        require(p.is_file(),"missing required document "+rel)
        source["v1/"+rel]=p
    for folder in DIRECTORIES:
        for p in (ROOT/folder).rglob("*"):
            require(not p.is_symlink(),"unexpected symlink "+str(p))
            if not p.is_file() or any(k in IGNORE for k in p.relative_to(ROOT).parts):
                continue
            rel=p.relative_to(ROOT).as_posix()
            if preview and p.suffix in (".part",".tmp"):
                continue
            # Rehearsals after the lock need every completed stage referenced by
            # the ledger. Omit only uncommitted alternate-replay work in progress.
            if preview and rel.startswith("runs/recheck/"):
                stage=rel.split("/")[2]
                if not (REPORTS/("recheck-"+stage+".json")).exists():
                    continue
            require(p.suffix.lower() not in FORBIDDEN and not p.name.startswith(".env") and
                    ".failure." not in p.name,"review excluded item "+rel)
            require(p.resolve().is_relative_to(ROOT.resolve()),"path leaves project")
            source["v1/"+rel]=p
    require(len({p.casefold() for p in source})==len(source),"case collision")
    for name in source:
        safe(name)
    journal={f"v1/{p}" for line in (RUNS/"ledger.jsonl").read_bytes().splitlines()
             for p in json.loads(line)["outputs"]}
    require(not (journal-source.keys()),"missing journal payload "+str(sorted(journal-source.keys())[:4]))
    if not preview:
        for name in ["studio/index.html","reports/browser.json","reports/viewer-frames.json","reports/runtime-cost.json",
                    "reports/rebuild-development.json","reports/native-contract.json","reports/portable.json",
                    "export/c99/verify/replay.c","export/c99/verify/replay.pxv",
                    "reports/post-timing.json","reports/post-timing.npz",
                    "reports/confirm-independent.json","reports/replication-independent.json",
                    "reports/reverse.json","reports/exchange.json","reports/message-controls.json",
                    "runs/pilot-final/manifest.json","reports/verification.json","native/README.md",
                    "reports/VALIDATION.md","runs/verification/tests.log"]:
            require("v1/"+name in source,"incomplete package "+name)
        from tools.provenance import inventory as sources
        from tools.receipts import collect
        require(sources()==read(ROOT/"SOURCE_MANIFEST.json"),"stale source manifest")
        require(collect()==read(REPORTS/"runtime-cost.json"),"stale cost or journal report")
        require(read(REPORTS/"browser.json")["viewer"]==filehash(ROOT/"studio/index.html"),"browser version")
        qa=read(REPORTS/"verification.json")
        require(qa["passed"] and qa["checks"]["source"]==filehash(ROOT/"SOURCE_MANIFEST.json") and
                qa["log"]==filehash(RUNS/"verification/tests.log"),"evidence changed after verification")
        for rel,meta in qa["checks"]["docs"].items():
            require("v1/"+rel in source and filehash(ROOT/rel)==meta["sha256"],"document changed "+rel)
    return dict(sorted(source.items()))


def validate(path,destination=None,expected=None):
    path=Path(path)
    sidecar=path.with_suffix(path.suffix+".sha256")
    actual=filehash(path)
    if expected is None:
        expected,name=sidecar.read_text("ascii").strip().split("  ")
        require(name==path.name,"sidecar path mismatch")
    require(actual==expected,"archive checksum")
    if destination:
        destination=Path(destination).resolve()
        require(not destination.exists() and destination.parent.is_dir(),"extract only into new directory")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(p.casefold() for p in names)) and INDEX in names,"archive names")
        for info in z.infolist():
            safe(info.filename)
            require(not info.is_dir() and info.external_attr>>16&0o170000==0o100000,"expected regular file")
        total=sum(i.file_size for i in z.infolist())
        require(total<500_000_000,"unexpected archive size")
        if destination:
            require(shutil.disk_usage(destination.parent).free>FLOOR+total+40_000_000,"extraction reserve")
        entries=[row.split("  ",1) for row in z.read(INDEX).decode("utf8").splitlines()]
        hashes={name:sha for sha,name in entries}
        require(len(entries)==len(hashes)==len(names)-1 and set(names)-{INDEX}==set(hashes),
                "checksum inventory incomplete")
        for name in names:
            # Reading each row checks its ZIP CRC as well as the independent inventory.
            data=z.read(name)
            if name!=INDEX:
                require(digest(data)==hashes[name],"changed member "+name)
            if destination:
                out=destination.joinpath(*safe(name).parts)
                require(out.resolve().is_relative_to(destination),"extraction path")
                out.parent.mkdir(parents=True,exist_ok=True)
                with out.open("xb") as f:
                    f.write(data)
                require(filehash(out)==digest(data),"different extracted bytes")
        return dict(sha256=actual,bytes=path.stat().st_size,unpacked_bytes=total,
            indexed_files=len(hashes),inventory_sha256=digest(z.read(INDEX)))


def write_archive(files,out):
    hashes={}
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for name in [*files,INDEX]:
            if name==INDEX:
                data="".join(f"{h}  {p}\n" for p,h in hashes.items()).encode()
            else:
                data=files[name].read_bytes()
                hashes[name]=digest(data)
            entry=zipfile.ZipInfo(name,(2000,1,1,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            z.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    return filehash(out)


def build(preview=False):
    space(True)
    files=inventory(preview)
    dest=ROOT/".build/preview.zip" if preview else ARCHIVE
    dest.parent.mkdir(exist_ok=True)
    total=sum(f.stat().st_size for f in files.values())
    require(shutil.disk_usage(ROOT).free>FLOOR+total+50_000_000,"build reserve")
    temp=dest.with_name(dest.name+f".{os.getpid()}.part")
    sha=write_archive(files,temp)
    result=validate(temp,expected=sha)
    if dest.exists() and not preview:
        require(filehash(dest)==sha,"refusing to overwrite a different release")
        temp.unlink()
    else:
        os.replace(temp,dest)
    atomic(dest.with_suffix(".zip.sha256"),sha+"  "+dest.name+"\n")
    require(validate(dest)==result,"post-build verification")
    print(dest,result,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview",action="store_true",help="development-only rehearsal in .build")
    parser.add_argument("--verify",type=Path,help="validate an archive and its adjacent .sha256")
    args=parser.parse_args()
    if args.verify:
        print(validate(args.verify))
    else:
        build(args.preview)
