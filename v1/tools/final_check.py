"""Final checks against the real release. Run before the archive is built."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import unquote,urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (ROOT,PILOT,REPORTS,RUNS,dump,read,canonical,atomic,filehash,verify,
                         environment,space,timestamp,mark)
from parallax.protocol import verify_lock
from tools.receipts import collect
from tools.provenance import inventory
from tools.portable import confirm as portable
from tools.check_tables import validate as check_tables
from tools.verify_replays import verify as join_replays
from tools.verify_timing import validate as verify_timing
from tools.release import require

DOCS=("README.md","VERDICT.md","REPORT.md","NEGATIVE_RESULTS.md","PROTOCOL.md",
      "UPSTREAM_NOTICES.md","reports/RELATED_WORK.md","reports/EXCHANGE_METHODS.md",
      "reports/DATA_GUIDE.md","reports/PILOT.md","native/README.md","reports/COMPARISONS.md",
      "reports/EXTENSIONS.md","reports/MECHANISMS.md","runs/history/README.md","export/c99/verify/README.md",
      "reports/VALIDATION.md")


def links():
    result={}
    for name in DOCS:
        path=ROOT/name
        n=0
        for link in re.findall(r"\[[^\]]*\]\(([^)\n]+)\)",path.read_text("utf8")):
            url=urlsplit(link)
            if url.scheme in ("http","https"):
                continue
            rel=unquote(url.path)
            p=(path.parent/rel).resolve() if rel else path
            require(p.is_relative_to(ROOT) or p.is_relative_to(PILOT),"file link outside release "+link)
            if p not in {REPORTS/"runtime-cost.json",REPORTS/"verification.json"}:
                require(p.exists(),"broken link "+name+" "+link)
            n+=1
        result[name]=dict(sha256=filehash(path),local_paths=n)
    return result


def guide_example():
    """Compiler validation of the public C99 usage example."""
    import shutil,tempfile
    cc=shutil.which("clang") or r"C:\Program Files\LLVM\bin\clang.exe"
    native=ROOT/"native"
    sample=(native/"README.md").read_text("utf8").split(chr(96)*3+"c\n",1)[1].split(chr(96)*3)[0]
    result=[]
    if not Path(cc).is_file():
        return dict(tested=False,reason="Clang unavailable")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        p=Path(tmp)/"usage.c"
        p.write_text(sample,encoding="utf8")
        for arch in ("x86_64","aarch64"):
            obj=Path(tmp)/(arch+".obj")
            args=["-std=c99","-ffreestanding","-Wall","-Wextra","-Wpedantic","-Werror",
                  "--target="+arch+"-pc-windows-msvc","-c","-I"+str(native),str(p),"-o",str(obj)]
            subprocess.run([cc,*args],check=True)
            result.append(dict(target=arch,translation=True))
    return dict(tested=True,checks=result)


def suites():
    t=time.monotonic()
    cmd=["-B","-m","unittest","discover","-s","tests","-v"]
    p=subprocess.run([sys.executable,*cmd],cwd=ROOT,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1",
        "PYTHONUTF8":"1"},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    data=p.stdout.replace(b"\r\n",b"\n")
    match=re.search(rb"Ran (\d+) tests? in",data)
    if not match or p.returncode!=0 or not data.strip().endswith(b"OK"):
        print(data[-2000:].decode("utf8",errors="replace"))
        raise RuntimeError("test failure")
    return dict(command=cmd,tests=int(match[1]),wall_s=time.monotonic()-t),data


def full():
    manifest=inventory()
    require(manifest==read(ROOT/"SOURCE_MANIFEST.json"),"source manifest")
    result=collect()
    require(read(REPORTS/"rebuild-development.json")["matched"],"cold development")
    require(read(REPORTS/"native-contract.json")["passed"],"native interface")
    for p in ("confirm","replication"):
        result_set=read(REPORTS/(p+"-results.json"))
        tests=result_set["tests"]
        require(len(tests)==6 and result_set["statistical_pass"]==all(x["passed"] for x in tests.values()),
                "invalid six-test conclusion")
        standalone=read(REPORTS/(p+"-independent.json"))
        for test,expected in standalone["tests"].items():
            for k,v in expected.items():
                require(abs(tests[test][k]-v)<1e-10,"independent "+test)
        diag=read(REPORTS/("diagnostics-"+p+".json"))
        require(diag["report"]==filehash(REPORTS/(p+"-results.json")),"diagnostics")
        trace=read(RUNS/"traces"/p/"index.json")
        require(trace["report"]==diag["report"],"trace identity")
        expect={(m,k) for m,row in result_set["rates"].items() for k,v in row.items()
                if isinstance(v,dict) and v["wins"]<v["n"]}
        require(expect=={(x["method"],x["regime"]) for x in trace["failures"]},
                "first-failure coverage "+p)
        for x in trace["failures"]:
            name=f"{x['group']:05d}-{x['regime']}-{x['method']}"
            for suffix in ("agent","audit"):
                require(f"{name}.{suffix}.json.gz" in trace["files"],"missing registered trace")
    hashes=read(REPORTS/"studio.json")
    browser=read(REPORTS/"browser.json")
    require(hashes["data"]==browser["viewer"]==filehash(ROOT/"studio/index.html"),"viewer drift")
    require(filehash(PILOT/"explore.html")==browser["pilot_viewer"],"pilot viewer drift")
    require({x["browser"] for x in browser["checks"]}>={"chrome","chromium"},"browser coverage")
    for x in browser["checks"]:
        require(not x["errors"] and not x["external_requests"] and x["offline"] and x["keyboard"] and
              x["examples"]==hashes["cases"] and x["controls"]==19 and
              {"deep link","zero marker","bound geometry"}<=set(x["checked"]),"browser inspection")
    for name,h in hashes["source"].items():
        require(filehash(ROOT/"studio"/name)==h,"template changed")
    frames=read(REPORTS/"viewer-frames.json")
    require(frames["viewer"]==hashes["data"] and frames["program"]==filehash(ROOT/"tools/framecheck.py")
            and frames["index"]==hashes["trace_index"],"frame test input drift")
    bundles=read(ROOT/"export/c99/verify/vectors.json")
    for browser_result in browser["checks"]:
        tested=frames["checks"][browser_result["browser"]]
        counts=tested["counts"]
        require(not tested["errors"] and tested["offline"] and tested["version"]==browser_result["version"]
            and counts["examples"]==hashes["cases"] and counts["maps"]==counts["frames"]*2
            and counts["sensor_cells"]==counts["frames"]*50
            and counts["candidate_actions"]==bundles["counts"]["benefit_ticks"]
            and counts["mapper_actions"]==bundles["counts"]["mapper_ticks"],"frame test coverage")
    for name in ("development","confirm","replication"):
        f=result["native"][name]
        for arch in ("x64","arm64"):
            tol=read(ROOT/"native/tolerances.json")
            for k,v in f["maxima"][arch].items():
                require(v<=tol[k],"native tolerance")
    replay={name:join_replays(name) for name in ("development","confirm","replication")}
    return dict(source=filehash(ROOT/"SOURCE_MANIFEST.json"),portable=portable(),tables=check_tables(),
                replay=replay,timing=verify_timing(),
                browser=filehash(REPORTS/"browser.json"),frames=filehash(REPORTS/"viewer-frames.json"),
                native=filehash(REPORTS/"native-contract.json"),
                profiles={k:obj["episodes"] for k,obj in result["profiles"].items()},
                updated_journal_outputs=result["ledger"]["latest_verified"])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--development",action="store_true",help="test only, do not write a final result")
    args=cli.parse_args()
    t=time.monotonic()
    started=timestamp()
    space(True)
    lock=verify_lock()
    stage={} if args.development else full()
    native=guide_example()
    tests,log=suites()
    print("Passed",tests["tests"],"tests",native,flush=True)
    verify()
    require(len([x for x in PILOT.rglob("*") if x.is_file()])==34,"fixture writes")
    require(verify_lock()==lock,"lock changed during QA")
    if args.development:
        return
    logpath=atomic(RUNS/"verification"/"tests.log",log)
    stage["docs"]=links()
    out=dump(REPORTS/"verification.json",dict(schema="parallax/verification-v1",
             lock=lock["digest"],environment=environment(),program=filehash(__file__),
             started=started,ended=timestamp(),passed=True,tests=tests,log=filehash(logpath),
             native_example=native,checks=stage,exceptions=[]))
    mark("python -B tools/final_check.py",t,[logpath,out],
         "python -B tools/receipts.py --write",
         "Engineering verification is separate from the six mission criteria.")


if __name__=="__main__":
    main()
