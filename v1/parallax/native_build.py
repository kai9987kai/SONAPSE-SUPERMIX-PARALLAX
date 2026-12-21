"""C99 production and trap-sanitized builds. No downloaded binaries or global changes."""
import ctypes as ct
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .io import ROOT,PILOT,REPORTS,dump,filehash,read,verify,space

BUILD=ROOT/".build"
NATIVE=ROOT/"native"
FLAGS=["-std=c99","-Wall","-Wextra","-Wpedantic","-Werror","-O2","-ffp-contract=off","-fstack-usage"]


def compile_c(san=False,bench=False):
    space()
    verify()
    BUILD.mkdir(exist_ok=True)
    stem="sanitized" if san else ("bench" if bench else "parallax")
    flags=list(FLAGS)
    if san:
        flags+=["-fsanitize=undefined,bounds","-fsanitize-trap=all"]
    steps=[]
    def call(argv):
        steps.append(list(map(str,argv)))
        return subprocess.run(argv,cwd=BUILD,check=True,capture_output=True,text=True).stdout
    files=["parallax.c"]+(["bench.c"] if bench else [])
    if os.name=="nt":
        llvm=Path(os.environ.get("LLVM_BIN",r"C:\Program Files\LLVM\bin"))
        cc=llvm/"clang.exe"
        flags+=["--target=x86_64-pc-windows-msvc","-ffreestanding","-fno-builtin",
                "-fno-stack-protector","-DPX_FREESTANDING"]
        out=stem+".dll"
        libs=[]
        imports={"ucrtbase":["expf","tanhf","memcpy","memset","memmove"]}
        if bench:
            imports["kernel32"]=["QueryPerformanceCounter","QueryPerformanceFrequency"]
        for dll,exports in imports.items():
            (BUILD/(dll+".def")).write_text(f"LIBRARY {dll}.dll\nEXPORTS\n"+"\n".join(exports)+"\n","ascii")
            call([llvm/"llvm-dlltool.exe","-m","i386:x86-64","-d",dll+".def","-l",dll+".lib"])
            libs.append(dll+".lib")
        objects=[]
        for i,src in enumerate(files):
            obj=stem+str(i)+".obj"
            call([cc,*flags,"-c","../native/"+src,"-o",obj])
            objects.append(obj)
        call([llvm/"lld-link.exe","/dll","/machine:x64","/noentry","/nodefaultlib","/timestamp:0",
              "/out:"+out,*objects,*libs])
        sizes=call([llvm/"llvm-size.exe","-A",out])
    else:
        cc=os.environ.get("CC","clang" if shutil.which("clang") else "cc")
        if san and "clang" not in call([cc,"--version"]).lower():
            flags[-1]="-fsanitize-undefined-trap-on-error"
        out=stem+(".dylib" if sys.platform=="darwin" else ".so")
        objects=[]
        for i,src in enumerate(files):
            obj=stem+str(i)+".o"
            call([cc,*flags,"-fPIC","-c","../native/"+src,"-o",obj])
            objects.append(obj)
        call([cc,"-shared","-o",out,*objects,"-lm"])
        sizes=call(["size","-A",out]) if sys.platform!="darwin" else call(["size",out])
    section={key:int(n) for key,n in re.findall(r"^(\.\w+)\s+(\d+)",sizes,re.M)}
    su=(BUILD/(stem+"0.su"))
    stack={}
    if su.exists():
        for line in su.read_text("utf8").splitlines():
            label,amount,kind=line.split("\t")
            if kind!="static":
                raise ValueError("dynamic frame "+label)
            stack[label.split(":")[-1]]=int(amount)
    desc=dict(compiler=call([cc,"--version"]).splitlines()[0],flags=flags,sections=section,
         binary_bytes=(BUILD/out).stat().st_size,binary_sha256=filehash(BUILD/out),stack=stack,
         commands=steps,source={f:filehash(NATIVE/f) for f in files+["parallax.h"]})
    dump(REPORTS/f"build-{stem}.json",desc)
    return BUILD/out


P=ct.c_void_p
I=ct.c_int
U=ct.c_uint32
Z=ct.c_size_t
B=ct.c_char_p


class Output(ct.Structure):
    _fields_=[("scores",ct.c_float*4),("advice_scores",ct.c_float*4),("known",U),("bits",U)]+[
        (n,ct.c_int8) for n in ("action","local_gru","donor","fallback","active","reject",
                                  "probe","reason","calls","axes")]


def library(path):
    import numpy as np
    from .adapters import weights
    lib=ct.CDLL(str(path))
    for name,args,rest in [
          ("size",[ct.c_uint],Z),("unpack",[P,B,Z],I),("decode",[B,Z,P],I),("encode",[U,P],I),
          ("sender_init",[P],None),("observe",[P,U,I],I),("finish",[P,P],I),
          ("init",[P,I],None),("reset",[P,B,Z],I),("copy",[P,P],None),
          ("step",[P,P,B,P,P],I),("replay",[P,P,B,B,Z,ct.c_uint,P,P],I)]:
        fn=getattr(lib,"px_"+name)
        fn.argtypes=args
        fn.restype=rest
    if ct.sizeof(Output)!=lib.px_size(2):
        raise ValueError("output ABI")
    raw=(PILOT/"ascent/core28_v1.pico").read_bytes()
    model=ct.create_string_buffer(lib.px_size(3))
    if lib.px_unpack(model,raw,len(raw)):
        raise ValueError("native model load")
    if lib.px_unpack(model,raw,len(raw)-1)!=-1:
        raise ValueError("bad length accepted")
    expected=np.concatenate([weights()[n].ravel() for n in ("w_ih","w_hh","b_ih","b_hh","head_w","head_b")])
    np.testing.assert_array_equal(np.frombuffer(model,np.float32),expected)
    return lib,model
