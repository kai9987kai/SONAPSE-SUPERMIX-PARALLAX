"""Generate C99 replay vectors from saved public observation and controller logs.
The default command verifies the released files without modifying evidence.
"""
from __future__ import annotations
import argparse
import collections
from contextlib import contextmanager
import gzip
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (RUNS,REPORTS,CORE,filehash,dump,read,atomic,digest,mark,space,timestamp,verify)
from tools.release import require

C99=ROOT/"export/c99"
CHECK=C99/"verify"
TRACES=RUNS/"traces/confirm"
CASES=CHECK/"replay.pxv"
INDEX=CHECK/"vectors.json"
REPORT=REPORTS/"portable.json"
WHY=["local","revoked","local solution","agree","test disputed exit","corrected task move","local task move"]
FLAGS=["-std=c99","-Wall","-Wextra","-Wpedantic","-Werror","-O2","-ffp-contract=off"]


def inputs():
    verify()
    for name,h in read(C99/"manifest.json").items():
        require(filehash(C99/name)==h,"C export changed "+name)
    require(filehash(C99/"core28_v1.pico")==CORE,"wrong packed model")
    index=read(TRACES/"index.json")
    require(index["report"]==filehash(REPORTS/"confirm-results.json"),"trace results changed")
    examples=index["examples"]
    require(len(examples)==32,"test count")
    data=bytearray(struct.pack("<4sH",b"PXV1",len(examples)))
    counts=collections.Counter()
    sources={}
    first=None
    def agent(name):
        key=name+".agent.json.gz"
        raw=(TRACES/key).read_bytes()
        h=digest(raw)
        require(h==index["files"][key],"agent input drift")
        sources[key]=h
        return json.loads(gzip.decompress(raw))
    for e in examples:
        stem=f"{e['group']:05d}"
        frames=agent(stem+"-sender")["ticks"]
        require(1<=len(frames)<=128,"donor length")
        benefit=agent(stem+"-"+e["regime"]+"-benefit")
        mapper=agent(stem+"-"+e["regime"]+"-mapper")
        packet=bytes.fromhex(benefit["packet"])
        require(len(packet)==4 and packet!=bytes(4) and mapper["packet"]=="00000000","packet status")
        data.extend(packet+bytes([len(frames)]))
        counts["sender_ticks"]+=len(frames)
        for i,t in enumerate(frames):
            motion=t["executed"]
            require(len(motion)==4 and sum(motion)<=1 and set(motion)<={0,1} and i==t["t"],"donor motion")
            data.extend(struct.pack("<IB",t["raw"],motion.index(1) if 1 in motion else 4))
        for mode,row in (("benefit",benefit),("mapper",mapper)):
            steps=row["ticks"]
            require(1<=len(steps)<=60,"receiver length")
            counts[mode+"_ticks"]+=len(steps)
            data.append(len(steps))
            prev=None
            for i,t in enumerate(steps):
                x=struct.unpack("<55f",bytes.fromhex(t["obs"]))
                require(x[50:54]==tuple(int(j==prev) for j in range(4)) and t["t"]==i,"command history")
                require(set(x[:25])<={-1.,0.,1.} and set(x[25:])<={0.,1.},"unrepresentable value")
                wall=sum(1<<j for j,a in enumerate(x[:25]) if a==1)
                erased=sum(1<<j for j,a in enumerate(x[:25]) if a==-1)
                items=sum(1<<j for j,a in enumerate(x[25:50]) if a==1)
                if first is None:
                    first=len(data)+13
                cmd=t["cmd"]
                require(cmd in range(4) and t["pickup"]==x[54] and t["resources"]==items,"command or item")
                data.extend(struct.pack("<III11BI",wall,erased,items,int(x[54]),cmd,t["active"],
                    t["probe"],t["reject"],t["axes"],WHY.index(t["why"]),t["calls"],t.get("local_gru",255),
                    t["donor"] if t["donor"] is not None else 255,t.get("fallback",cmd),t["known"]))
                prev=cmd
                counts["snapshots"]+=1
                counts["packet_use"]+=t["active"]
                counts["probes"]+=t["probe"]
                counts["rejections"]+=t["reject"]
                counts["erased_frames"]+=bool(erased)
    require(first and first<len(data),"empty vectors")
    audit=dict(schema="parallax/pxv1",sha256=digest(data),bytes=len(data),counts=dict(counts),
        examples=len(examples),receivers=len(examples)*2,groups=len({e["group"] for e in examples}),
        regimes=len({e["regime"] for e in examples}),files=sources,index=filehash(TRACES/"index.json"),
        generator=filehash(__file__),replay=filehash(CHECK/"replay.c"),export=filehash(C99/"manifest.json"),
        scope="Saved decision sequences in viewer order, no world simulation. Only agent logs supply inputs.")
    return bytes(data),audit,first


@contextmanager
def scratch():
    """Windows can hold a mapping briefly after an emulated child has exited."""
    tmp=tempfile.TemporaryDirectory(dir=ROOT/".build",prefix="pxv")
    try:
        yield Path(tmp.name)
    finally:
        for attempt in range(10):
            try:
                tmp.cleanup()
                break
            except PermissionError:
                if attempt==9:
                    raise
                time.sleep(.1*(attempt+1))


def test(arch,data,first):
    flags=FLAGS.copy()
    with scratch() as base:
        wd=base/"verify"
        wd.mkdir()
        for name in ("parallax.h","parallax.c","core28_v1.pico"):
            shutil.copyfile(C99/name,base/name)
        shutil.copyfile(CHECK/"replay.c",wd/"replay.c")
        commands=[]
        hidden=getattr(subprocess,"CREATE_NO_WINDOW",0)
        def run(cmd,**kw):
            return subprocess.run(list(map(str,cmd)),cwd=wd,capture_output=True,creationflags=hidden,**kw)
        if os.name=="nt":
            llvm=Path(shutil.which("clang") or r"C:\Program Files\LLVM\bin\clang.exe").parent
            def build(name,*args):
                commands.append([name,*args])
                p=run([llvm/(name+".exe"),*args])
                if p.returncode:
                    raise RuntimeError(p.stderr.decode(errors="replace"))
                return p.stdout.decode(errors="replace")
            compiler=build("clang","--version").splitlines()[0]
            triple,machine,code={"x64":("x86_64","i386:x86-64",0x8664),
                                 "arm64":("aarch64","arm64",0xaa64)}[arch]
            flags+=["--target="+triple+"-pc-windows-msvc","-ffreestanding","-DPX_FREESTANDING",
                    "-fno-builtin","-fno-stack-protector","-fsanitize=undefined,bounds","-fsanitize-trap=all"]
            build("clang",*flags,"-c","../parallax.c","-o","parallax.obj")
            build("clang",*flags,"-c","replay.c","-o","replay.obj")
            for dll,exports in (("ucrtbase","expf tanhf memset memcpy memmove memcmp fopen fread fgetc ferror fclose"),
                                ("kernel32","ExitProcess")):
                (wd/(dll+".def")).write_text("LIBRARY "+dll+".dll\nEXPORTS\n"+"\n".join(exports.split())+"\n","ascii")
                build("llvm-dlltool","-m",machine,"-d",dll+".def","-l",dll+".lib")
            binary=wd/"replay.exe"
            build("lld-link","/machine:"+arch,"/entry:px_entry","/nodefaultlib","/timestamp:0","/subsystem:console",
                  "/out:replay.exe","parallax.obj","replay.obj","ucrtbase.lib","kernel32.lib")
            pe=binary.read_bytes()
            require(struct.unpack_from("<H",pe,struct.unpack_from("<I",pe,60)[0]+4)[0]==code,"wrong PE target")
        else:
            cc=os.environ.get("CC","cc")
            compiler=run([cc,"--version"],check=True).stdout.decode(errors="replace").splitlines()[0]
            binary=wd/"replay"
            commands.append([cc,*flags,"../parallax.c","replay.c","-lm","-o","replay"])
            p=run(commands[-1])
            if p.returncode:
                raise RuntimeError(p.stderr.decode(errors="replace"))
        outcomes={}
        corrupt=bytearray(data)
        corrupt[first]^=1
        for name,fixture,expect in [("unaltered",data,0),("changed_command",corrupt,27),
                ("truncated",data[:-1],21),("trailing",data+b"\0",21),
                ("wrong_packet",data[:6]+bytes([data[6]^1])+data[7:],23)]:
            (wd/"replay.pxv").write_bytes(fixture)
            result=run([binary],timeout=60)
            require(result.returncode==expect,
                    f"{arch} {name} got {result.returncode}, expected {expect}. {result.stderr[:200]}")
            outcomes[name]=result.returncode
        return dict(target=arch,compiler=compiler,build=commands,binary=filehash(binary),exit_codes=outcomes)


def confirm():
    data,audit,_=inputs()
    require(CASES.read_bytes()==data and read(INDEX)==audit,"portable fixture changed")
    rec=read(REPORT)
    require(rec["index"]==filehash(INDEX) and rec["passed"],"portable replay receipt")
    require({r["target"] for r in rec["checks"]}=={"x64","arm64"},"missing executed targets")
    for r in rec["checks"]:
        require(r["exit_codes"]=={"unaltered":0,"changed_command":27,"truncated":21,"trailing":21,
                                   "wrong_packet":23},"invalid negative check")
    return dict(sha256=filehash(REPORT),vectors=filehash(CASES),ticks=audit["counts"]["snapshots"])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true",help="create the publisher's vectors and receipt")
    cli.add_argument("--vectors-only",action="store_true",help="reconstruct and compare without a compiler")
    args=cli.parse_args()
    started=timestamp()
    clock=time.monotonic()
    space(True)
    data,audit,first=inputs()
    if args.vectors_only:
        require(not args.write,"cannot generate and check in the same mode")
        print(confirm())
        return
    if args.write:
        require(not any(x.exists() for x in (INDEX,CASES,REPORT)),"publisher outputs already exist")
    else:
        require(read(INDEX)==audit and CASES.read_bytes()==data,"released input drift")
    (ROOT/".build").mkdir(exist_ok=True)
    arches=["x64","arm64"] if os.name=="nt" and ("arm" in platform.machine().lower() or
        "arm" in os.environ.get("PROCESSOR_ARCHITEW6432","").lower() or
        "arm" in os.environ.get("PROCESSOR_ARCHITECTURE","").lower()) else (["x64"] if os.name=="nt" else [platform.machine()])
    if args.write and os.name=="nt":
        arches=["x64","arm64"]
    rows=[test(k,data,first) for k in arches]
    print(arches,audit["counts"],audit["bytes"],"bytes",audit["sha256"])
    if args.write:
        atomic(CASES,data)
        dump(INDEX,audit)
        dump(REPORT,dict(schema="parallax/portable-v1",started=started,ended=timestamp(),checks=rows,
            passed=True,index=filehash(INDEX),exceptions=[]))
        print(confirm())
        mark("python -B tools/portable.py --write",clock,[CASES,INDEX,REPORT],
             "python -B tools/portable.py","Portable vectors replay decisions on fixed inputs. See the physical episode parity separately.")


if __name__=="__main__":
    main()
