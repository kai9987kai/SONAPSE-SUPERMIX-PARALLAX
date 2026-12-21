"""Exercise the public C99 contract on strict and sanitizer-trap builds.

Run separately from the compiler-free Python suite.
"""
import ctypes as ct
import itertools
import math
import os
from pathlib import Path
import random
import struct
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import (PILOT,REPORTS,dump,filehash,verify,mark,space,environment,timestamp)
from parallax.native_build import compile_c,library,Output
from parallax.native_check import parser
from parallax.packet import encode

F=(1<<25)-1
NONE=0xffffffff


def check(test,why):
    if not test:
        raise ValueError(why)


def run(san):
    binary=compile_c(san=san)
    lib,model=library(binary)
    summary=dict(binary=filehash(binary),sanitized=san,packet_examples=parser(lib))
    word=ct.c_uint32()
    out=ct.create_string_buffer(4)
    packed=(PILOT/"ascent/core28_v1.pico").read_bytes()
    m0=bytes(model)
    for i in range(12):
        damaged=packed[:i]+bytes([packed[i]^1])+packed[i+1:]
        check(lib.px_unpack(model,damaged,len(damaged))==-1,"header")
        check(bytes(model)==m0,"invalid header changed model")
    summary["header_rejections"]=12
    check(lib.px_size(99)==0,"unknown size")
    check(lib.px_decode(None,4,ct.byref(word))==-1 and word.value==NONE,"null packet")
    check(lib.px_decode(b"\0"*4,4,None)==-1,"null destination")
    check(lib.px_encode(0,None)==-1,"null encoder")
    for high in range(128):
        for mask in (0,1,4096,0xabcde,F):
            v=(high<<25)|mask
            b=struct.pack("<I",v)
            rc=lib.px_decode(b,4,ct.byref(word))
            status=1 if high==1 else (0 if v==0 else -1)
            check(rc==status and word.value==(mask if status==1 else NONE),"packet prefix")
    summary["prefix_cases"]=128*5
    n=0
    for cells in itertools.combinations(range(25),5):
        mask=sum(1<<k for k in cells)
        check(lib.px_encode(mask,out)==0 and out.raw==encode(mask),"five-bit wire")
        check(lib.px_decode(out.raw,4,ct.byref(word))==1 and word.value==mask,"five-bit parse")
        n+=1
    check(n==math.comb(25,5),"mask count")
    summary["five_bit_roundtrips"]=n
    send=ct.create_string_buffer(lib.px_size(4))
    lib.px_sender_init(send)
    start=send.raw
    for word_value,motion in ((F+1,0),(NONE,-1),(0,-2),(0,4)):
        check(lib.px_observe(send,word_value,motion)==-1 and send.raw==start,"bad sensor")
    for i in range(128):
        check(lib.px_observe(send,0,-1)==0,"frame cap early")
    closed=send.raw
    check(lib.px_observe(send,0,-1)==-1 and send.raw==closed,"frame overrun")
    check(lib.px_finish(send,out)==0 and out.raw==b"\0"*4,"ambiguous sensor")
    closed=send.raw
    check(lib.px_finish(send,out)==-1 and lib.px_observe(send,0,1)==-1 and send.raw==closed,
          "transmission repeated")
    for mask in (0,1,4096,0x1f,F):
        for a in (0,2):
            for b in (1,3):
                lib.px_sender_init(send)
                for x in (-1,a,b):
                    check(lib.px_observe(send,mask,x)==0,"clear patch")
                check(lib.px_finish(send,out)==0 and out.raw==encode(mask),"executed translations")
    summary["static_sender_combinations"]=20
    summary["sender_frame_limit_checked"]=True
    rng=random.Random(932184)
    state=ct.create_string_buffer(lib.px_size(0))
    second=ct.create_string_buffer(lib.px_size(0))
    work=ct.create_string_buffer(lib.px_size(1))
    scratch=ct.create_string_buffer(lib.px_size(1))
    result,other=Output(),Output()
    def step(data,agent=state,temp=work,diagnostics=result):
        return lib.px_step(agent,model,data,temp,ct.byref(diagnostics))
    def frame(cmd=None):
        x=[0.]*55
        if cmd is not None:
            x[50+cmd]=1.
        return x
    def pack(x):
        return struct.pack("<55f",*x)
    lib.px_init(state,5)
    blank=pack(frame())
    check(step(blank)==-1,"invalid mode")
    lib.px_init(state,2)
    check(lib.px_reset(state,encode(0),4)==1,"reset")
    start=state.raw
    for i in range(55):
        for value in (float("nan"),float("inf"),-.5,.5,2.):
            x=frame()
            x[i]=value
            check(step(pack(x))==-2 and state.raw==start,"invalid input side effect")
    for i in range(25,55):
        x=frame()
        x[i]=-1.
        check(step(pack(x))==-2 and state.raw==start,"unsupported erasure")
    summary["invalid_observations"]=55*5+30
    x=frame(0)
    x[53]=1
    check(step(pack(x))==-3 and state.raw==start,"multiple commands")
    check(step(pack(frame(1)))==-4 and state.raw==start,"mismatched command")
    for i in range(25):
        x=frame()
        x[i]=-1.
        lib.px_reset(state,encode(0),4)
        check(step(pack(x))>=0 and result.reject==1 and result.known==0 and
              result.calls==1 and result.active==0,"erasure evidence")
    summary["erasure_positions"]=25
    # Verify that an invocation with one agent never changes another, even when
    # they share weights and reuse the same scratch. Snapshot over the full horizon.
    calls=0
    for mode in range(3):
        for msg in (b"\0"*4,encode(0),encode(0x1f),encode(4096),b"x",b"\xff"*4):
            lib.px_init(state,mode)
            lib.px_reset(state,msg,len(msg))
            start=state.raw
            cmd=None
            probes=0
            for tick in range(60):
                x=frame(cmd)
                for i in range(25):
                    if i!=12:
                        x[i]=float(rng.randint(0,1))
                obs=pack(x)
                lib.px_copy(second,state)
                snapshot=second.raw
                lib.px_copy(state,state)
                check(state.raw==snapshot,"self-copy")
                cmd=step(obs)
                check(0<=cmd<4 and result.action==cmd and 0<=result.calls<=2,"invalid decision")
                check(second.raw==snapshot,"aliasing")
                if result.probe:
                    check(tick<8 and probes<2,"attempt budget")
                    probes+=1
                # A scratch buffer with different bytes cannot change the result.
                ct.memset(scratch,0x5a,ct.sizeof(scratch))
                twin=step(obs,second,scratch,other)
                check((cmd,state.raw,bytes(result))==(twin,second.raw,bytes(other)),"snapshot mismatch")
                calls+=2
            final=state.raw
            check(step(pack(frame(cmd)))==-1 and state.raw==final,"61st action")
            lib.px_reset(state,msg,len(msg))
            check(state.raw==start,"reset residue")
    summary.update(snapshot_pairs=calls//2,receiver_overrun_cases=18)
    # A malformed or absent packet must never change any mapper action.
    malformed=[b"",b"?",b"\0"*3,b"\0"*5,struct.pack("<I",1),struct.pack("<I",1<<26)]
    for msg in [b"\0"*4,*malformed]:
        lib.px_init(state,2)
        lib.px_init(second,1)
        status=lib.px_reset(state,msg,len(msg))
        check(status==(0 if msg==b"\0"*4 else -1),"fallback status")
        lib.px_reset(second,b"\0"*4,4)
        cmd=None
        for i in range(60):
            x=frame(cmd)
            x[:25]=[rng.choice([0.,1.,-1.]) if j!=12 else 0. for j in range(25)]
            obs=pack(x)
            cmd=step(obs)
            check(0<=cmd<4 and cmd==step(obs,second,work,other) and result.active==0,"fallback action")
    summary.update(matched_fallback_ticks=(1+len(malformed))*60)
    check(m0==model.raw,"mutated shared weights")
    summary.update(shared_weights_unchanged=True)
    return summary


def main():
    verify()
    start=time.monotonic()
    begin=timestamp()
    tests=[run(san) for san in (False,True)]
    target=dump(REPORTS/"native-contract.json",dict(program=filehash(__file__),builds=tests,
           start=begin,end=timestamp(),environment=environment(),passed=True))
    mark("python -B tools/test_native.py",start,[target],"python -m unittest discover -s tests -v",
         "Direct C API checks in the host Python process. Other architectures have a separate full parity run.")
    print(tests)


if __name__=="__main__":
    main()
