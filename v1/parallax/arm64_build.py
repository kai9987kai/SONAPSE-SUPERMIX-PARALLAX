"""Build a second, direct Windows-on-Arm test program. No cross-architecture FFI."""
from __future__ import annotations
from pathlib import Path
import os
import re
import shutil
import struct
import subprocess
import numpy as np

from .adapters import weights
from .native_build import BUILD,FLAGS,NATIVE
from .io import PILOT,REPORTS,verify,dump,filehash

FOLDER=BUILD/"arm64"


def build():
    verify()
    FOLDER.mkdir(parents=True,exist_ok=True)
    if os.name!="nt":
        raise RuntimeError("Windows ARM64 validation is a separate optional measurement")
    llvm=Path(shutil.which("clang") or r"C:\Program Files\LLVM\bin\clang.exe").parent
    commands=[]
    def run(name,*args):
        commands.append([name,*args])
        return subprocess.check_output([str(llvm/(name+".exe")),*args],cwd=FOLDER,text=True)
    flags=FLAGS+["--target=aarch64-pc-windows-msvc","-ffreestanding","-DPX_FREESTANDING"]
    for name in ("parallax","bench","windows_probe"):
        run("clang",*flags,"-c","../../native/"+name+".c","-o",name+".obj")
    exports={"ucrtbase":["expf","tanhf","memcpy","memset","memmove","memcmp"],
             "kernel32":["GetStdHandle","ReadFile","WriteFile","ExitProcess",
                         "QueryPerformanceCounter","QueryPerformanceFrequency"]}
    for dll,names in exports.items():
        (FOLDER/(dll+".def")).write_text(f"LIBRARY {dll}.dll\nEXPORTS\n"+"\n".join(names)+"\n","ascii")
        run("llvm-dlltool","-m","arm64","-d",dll+".def","-l",dll+".lib")
    run("lld-link","/machine:arm64","/dll","/noentry","/nodefaultlib","/timestamp:0",
        "/out:controller.dll","parallax.obj","ucrtbase.lib")
    run("lld-link","/machine:arm64","/entry:px_entry","/subsystem:console","/nodefaultlib","/timestamp:0",
        "/out:probe.exe","parallax.obj","bench.obj","windows_probe.obj","ucrtbase.lib","kernel32.lib")
    desc=run("llvm-size","-A","controller.dll")
    sections={k:int(n) for k,n in re.findall(r"^(\.\w+)\s+(\d+)",desc,re.M)}
    frames={}
    for line in (FOLDER/"parallax.su").read_text("utf8").splitlines():
        label,amount,kind=line.split("\t")
        if kind!="static":
            raise ValueError("dynamic stack frame")
        frames[label.split(":")[-1]]=int(amount)
    image=FOLDER/"probe.exe"
    exe=image.read_bytes()
    machine=struct.unpack_from("<H",exe,struct.unpack_from("<I",exe,60)[0]+4)[0]
    if machine!=0xaa64:
        raise ValueError("wrong machine target")
    info=dict(compiler=run("clang","--version").splitlines()[0],machine=hex(machine),
        commands=commands,sections=sections,stack=frames,probe=filehash(image),
        dll=filehash(FOLDER/"controller.dll"),dll_bytes=(FOLDER/"controller.dll").stat().st_size,
        source={k:filehash(NATIVE/k) for k in ("parallax.c","parallax.h","bench.c","windows_probe.c")})
    dump(REPORTS/"build-arm64.json",info)
    return image


class Bridge:
    """Local binary test transport. The driver receives observations, never evaluator metadata."""
    def __init__(self,path):
        self.child=subprocess.Popen([str(path)],cwd=FOLDER,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                   creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            raw=(PILOT/"ascent/core28_v1.pico").read_bytes()
            self.send(raw)
            *self.sizes,self.freq=struct.unpack("<7Q",self.recv(56))
            if self.sizes[2]!=52 or self.sizes[3]!=29024 or not self.freq:
                raise ValueError("unexpected ARM64 ABI")
            data=np.frombuffer(self.recv(29024),"<f4")
            expected=np.concatenate([weights()[k].ravel() for k in
                ("w_ih","w_hh","b_ih","b_hh","head_w","head_b")])
            np.testing.assert_array_equal(data,expected)
        except BaseException:
            self.child.kill()
            self.child.wait()
            raise

    def send(self,data):
        self.child.stdin.write(data)
        self.child.stdin.flush()

    def recv(self,size):
        buf=self.child.stdout.read(size)
        if len(buf)!=size:
            raise RuntimeError("short result from ARM64 driver, exit "+str(self.child.poll()))
        return buf

    def __enter__(self):
        return self

    def __exit__(self,kind,exc,tb):
        try:
            if self.child.poll() is None:
                self.send(bytes(16))
                self.child.stdin.close()
                if self.child.wait(timeout=10)!=0 and kind is None:
                    raise RuntimeError("ARM64 validation failed")
        finally:
            if self.child.poll() is None:
                self.child.kill()
                self.child.wait()
            self.child.stdout.close()

    def sender(self,steps):
        pairs=[]
        for t in steps:
            motion=t["executed"]
            pairs.append(struct.pack("<ii",t["raw"],motion.index(1) if 1 in motion else -1))
        self.send(struct.pack("<4I",1,len(steps),0,0)+b"".join(pairs))
        return self.recv(4)

    def call(self,mode,packet,obs):
        n,rem=divmod(len(obs),220)
        if not (1<=n<=60) or rem or len(packet)>5:
            raise ValueError("frame length")
        self.send(struct.pack("<4I",2,mode,n,len(packet))+packet.ljust(5,b"\0")+obs)
        status,count,error=struct.unpack("<iIi",self.recv(12))
        return status,error,self.recv(276*count)

    def bench(self,packet,obs,off):
        n,rem=divmod(len(obs),220)
        if not 1<=n<=60 or rem or len(packet)!=4:
            raise ValueError("benchmark input")
        self.send(struct.pack("<4I",3,n,off,0)+packet+obs)
        return np.frombuffer(self.recv(24*n),"<u8").reshape(n,3).copy()


if __name__=="__main__":
    with Bridge(build()) as host:
        print("ARM64",host.sizes,host.freq)
        print(host.call(2,bytes(4),bytes(220))[:2])
