"""Evaluation only. The controller consumes one serialized observation at a time."""
import random
import numpy as np
from .adapters import Courier, bits, pack, decode_transcript
from .controls import LOCAL, LARGE, REFERENCES
from .memory import Receiver
from .io import CORE
from .packet import encode, decode, ABSENT, transcript
from .worlds import generate, Batch, source_hash, stream, fault, Timeline

NAMES="NSWE"
CHECKPOINT=CORE[:16]


def deploy(g,trace=False):
    layout=generate(g["source"])
    if layout.digest!=g["native_source"] or source_hash(layout)!=g["source_hash"]:
        raise ValueError("source drift")
    world=Batch([layout])
    p=Courier()
    noise=bits(g["mask"])
    frames,cmds,motion,logs=[],[],[],[]
    found=-1
    attempted=0
    while world.live[0]:
        s=world.sense()
        raw=s.occupancy[0]^noise
        if p.t<3:
            frames.append(pack(raw))
            if p.t>0:
                motion.append(int(s.motion[0].any()))
        act=p.step(raw.tobytes(),s.beacon[0].astype("<f4").tobytes(),s.motion[0].tobytes())
        if p.t<=2:
            if act!=(1,2)[p.t-1]:
                raise ValueError("sender schedule")
            attempted+=1
        cmds.append(act)
        if found<0 and p.encoder.cal.mask is not None:
            found=p.t-1
        if trace:
            logs.append(dict(t=p.t-1,raw=pack(raw),base=p.base,cmd=act,mask=p.encoder.cal.mask,
                             executed=s.motion[0].tolist()))
        world.step([act])
    # No terminal sense(). Disconnect before creating any recipient.
    message=p.encoder.finish()
    if decode(message) not in (None,g["mask"]) or len(frames)!=3:
        raise ValueError("unexpected exact-model packet")
    payload=transcript(frames,cmds[:2],motion)
    short=decode_transcript(payload)
    result=dict(g=g["id"],win=int(world.success[0]),steps=p.t,hits=int(world.hits[0]),
                probes=attempted,overrides=p.overrides,found=found,packet=message.hex(),
                path="".join("NESW"[a] for a in cmds),bars=payload.hex(),short=short.hex())
    return (result,logs) if trace else result


def treatment(method,g,regime,d):
    if method in (*LOCAL,*LARGE,"raw","clean"):
        return ABSENT,0
    if method=="oracle":
        return encode(fault(g,regime)),4
    if method=="empty":
        return ABSENT,4
    if method=="constant":
        return encode(0),4
    if method=="shuffle":
        return bytes.fromhex(d["shuffled_packet"]),4
    if method=="wrong5":
        return encode(d["unrelated"]),4
    if method=="short_mask":
        return bytes.fromhex(d["short"]),4
    if method=="transcript":
        return decode_transcript(bytes.fromhex(d["bars"])),11
    return bytes.fromhex(d["packet"]),4


def assign(groups,donors,seed):
    """Donor permutation and wrong word are diagnostic only, assigned within a split."""
    for split in sorted({g["split"] for g in groups}):
        sub=[g for g in groups if g["split"]==split]
        rng=random.Random(stream(seed,"message permutation "+split))
        rng.shuffle(sub)
        for i,g in enumerate(sub):
            peer=sub[(i+1)%len(sub)]["id"]
            r=donors[g["id"]]
            r["shuffled_id"]=peer
            r["shuffled_packet"]=donors[peer]["packet"]
            while True:
                m=sum(1<<i for i in rng.sample(range(25),5))
                if m not in (g["mask"],g["other"]):
                    r["unrelated"]=m
                    break


class Guard:
    def __init__(self,replay=False):
        self.cap=5 if replay else 2
        self.probes=self.calls=self.overrides=self.peak=0
        self.branches=[0,0,0]
        self.mask=0

    def step(self,t,cmd,info,delta):
        if type(cmd) is not int or cmd not in range(4) or info["cmd"]!=cmd:
            raise ValueError("invalid action")
        if not 0<=t<60 or not 0<=delta<=self.cap:
            raise ValueError("inference budget")
        if info["probe"]:
            if t>=8 or self.probes>=2:
                raise ValueError("illegal diagnostic")
            self.probes+=1
            self.mask|=1<<t
        elif cmd not in (info["local"],info["donor"] if info["active"] else None):
            raise ValueError("non-task action")
        self.overrides+=int(cmd!=info["base"])
        self.calls+=delta
        self.peak=max(self.peak,delta)


def divergence(a,b,start=0):
    if start<0:
        return -1
    return next((t for t in range(start,min(len(a),len(b))) if a[t]!=b[t]),-1)


def compare(row,local,counterpart=None):
    first=divergence(row["path"],local["path"])
    row["first_L"]=first
    row["before_id"]=first if first>=0 and (row["found"]<0 or first<row["found"]) else -1
    if counterpart is not None:
        row["post_reject"]=divergence(row["path"],counterpart["path"],row["reject"])
    if (row["bytes"]==4 and (row["packet"]==ABSENT.hex() or row["reject"]==0)
        and row["m"] not in ("oracle",)):
        if first!=-1 or (row["steps"],row["win"])!=(local["steps"],local["win"]):
            raise ValueError("unmatched fallback")


def episode(timeline,donor,method,fallback="ES",model=None,trace=False,packet=None):
    g,regime=timeline.g,timeline.regime
    msg,nbytes=treatment(method,g,regime,donor)
    if packet is not None:
        msg,nbytes=packet,len(packet)
    w=timeline.reset()
    p=Receiver(method,fallback,model)
    p.reset(msg)
    guard=Guard(method=="replay4")
    start=reject=found=disagree=first_diff=-1
    hits=blocked_probes=common=common_hits=used=conflicts=0
    one=two=0
    prev=None
    path=[]
    legal,audit=[],[]
    while not w.done:
        t=w.t
        if method=="oracle" and regime=="mid_swap" and t==8:
            # Privileged only. The replacement reference charges another packet.
            p.hint=fault(g,regime,t)
            nbytes+=4
        obs,prev=timeline.view(w,prev,clean=method=="clean")
        before=p.calls
        cmd=p.step(obs)
        info=p.log
        delta=p.calls-before
        guard.step(t,cmd,info,delta)
        one+=int(delta>=1)
        two+=int(delta>=2)
        if info["mask"] is not None and found<0:
            found=t
        if info["disagree"] and disagree<0:
            disagree=t
        if info["active"]:
            used+=1
            if start<0:
                start=t
        if info["reject"] and reject<0:
            reject=t
        paired=(info["active"] and info["local"] is not None and info["donor"] is not None)
        agree=paired and info["local"]==info["donor"]
        if paired and not agree and first_diff<0:
            first_diff=t
        common+=int(agree)
        path.append(NAMES[cmd])
        pos=w.pos
        door_visible=(timeline.door is not None and t==timeline.door[0] and
                      max(abs(pos[i]-timeline.door[i+1]) for i in (0,1))<=2)
        w.step(cmd)
        blocked=w.pos==pos
        hits+=int(blocked)
        blocked_probes+=int(blocked and info["probe"])
        common_hits+=int(agree and blocked)
        if trace:
            legal.append({**info,"obs":obs.hex(),"calls":delta,"status":p.status,
                          "pickup":int(np.frombuffer(obs,"<f4")[54]),
                          "scores":None if p.first.logits is None else p.first.logits[0].tolist(),
                          "advice_scores":None if p.second.logits is None or info["donor"] is None
                          else p.second.logits[0].tolist()})
            audit.append(dict(pos=list(map(int,pos)),next=list(map(int,w.pos)),blocked=blocked,
                     picked=int(w.got),collected=w.collected,door_visible=bool(door_visible),
                     fault=fault(g,regime,t)))
    if guard.calls!=p.calls or guard.probes!=p.probes:
        raise ValueError("meter mismatch")
    row=dict(g=g["id"],r=regime,m=method,checkpoint=CHECKPOINT,win=int(w.success),steps=w.t,
             D=donor["win"],hits=hits,pickups=w.collected,probes=guard.probes,
             probe_ticks=guard.mask,overrides=guard.overrides,blocked_probes=blocked_probes,
             passive=w.t-guard.probes,peak_calls=guard.peak,calls=guard.calls,
             first_calls=one,second_calls=two,recomputed=guard.calls-one-two,
             packet=msg.hex(),bytes=nbytes,parse=p.status,first=start,used=used,reject=reject,
             disagrees=disagree,found=found,branch_diff=first_diff,agree=common,
             agree_blocked=common_hits,conflicts=p.evidence.conflicts,path="".join(path))
    if trace:
        return row,legal,audit
    return row
