"""Disjoint reverse experiment. Scoring uses action strings and independent map arithmetic."""
from __future__ import annotations
from collections import Counter,defaultdict
import random
import time

from .adapters import bits
from .audit import DIRECTIONS,physics
from .followup import execute,prerequisites
from .io import (ROOT,RUNS,REPORTS,read,dump,mark,filehash,space,CORE,APEX)
from .jobs import verified
from .packet import ABSENT,encode,decode
from .partition import retire,records,disjoint,pools,unused
from .reverse_policy import PicoSender,ApexReceiver,ARMS
from .statistics import summary
from .worlds import (generate,source_hash,target,target_hash,load_target,valid_layout,
                     Timeline,Batch,stream,fault)
PLAN=ROOT/"supplement/reverse-plan.json"


def layouts(spec):
    """Select unseen pairs and maps. Existing role names are retained only for hash checking."""
    pilot,used,maps,_=retire("replication")
    used,maps=disjoint(records("replication"),used,maps)
    original=used.copy(),maps.copy()
    families,special=pools(pilot)
    seed=spec["seed"]
    rng=random.Random(stream(seed,"reverse sensors"))
    slots=[]
    for family in ("row","column"):
        chosen=unused(used,families,family,spec[family],rng)
        for j,(a,b) in enumerate(chosen):
            for rep in range(spec["repeats"]):
                slots.append((family,j,a,b,rep))
    def draw(center=None):
        while True:
            x=sum(1<<j for j in rng.sample(range(25),5))
            if x in used or x in special or (center is not None and x&4096!=center):
                continue
            used.add(x)
            return x
    for j in range(spec["ordinary"]):
        a=draw()
        slots.append(("ordinary",j,a,draw(a&4096),0))
    slots.extend(("healthy",j,0,0,0) for j in range(spec["healthy"]))
    random.Random(stream(seed,"reverse order")).shuffle(slots)
    result=[]
    for i,(family,j,a,b,rep) in enumerate(slots):
        for k in range(100):
            src=1+stream(seed,"apex recipient",[i,k])%4294967295
            l=generate(src)
            sh=source_hash(l)
            if sh not in maps:
                maps.add(sh)
                break
        else:
            raise RuntimeError("no fresh APEX layout")
        for k in range(100):
            tgt=stream(seed,"pico donor",[i,k])%4294967296
            w=target(tgt)
            th=target_hash(w,"rect")
            if th not in maps and valid_layout(w):
                maps.add(th)
                break
        else:
            raise RuntimeError("no fresh PICO layout")
        result.append(dict(id=i,cluster=f"reverse/{family}/{j}",family=family,repeat=rep,
                split="reverse",mask=a,other=b,source=src,target=tgt,source_hash=sh,target_hash=th,
                topology="rect",native_source=l.digest,native_target=w.fingerprint(),door=[-1,-1,-1]))
    disjoint(result,*original)
    return result


def regimes(g):
    if g["family"]=="ordinary":
        return ("persistent","random")
    return ("healthy",) if g["family"]=="healthy" else ("structured",)


def transmit(g):
    tl=Timeline(g,"persistent")
    w=tl.reset()
    p=PicoSender()
    commands=[]
    hits=blocked=0
    while not w.done:
        obs,_=tl.view(w)
        a=p.step(obs)
        if w.t<2 and a!=(3,1)[w.t]:
            raise ValueError("reverse sender schedule")
        commands.append("NSWE"[a])
        pos=w.pos
        w.step(a)
        hits+=int(w.pos==pos)
        blocked+=int(w.pos==pos and w.t<=2)
    packet=p.finish()
    if p.policy.forwards!=w.t or decode(packet) not in (None,g["mask"]):
        raise ValueError("reverse source contamination")
    return dict(g=g["id"],r="sender",m="PICO",checkpoint=CORE,path="".join(commands),
                steps=w.t,win=int(w.success),packet=packet.hex(),calls=p.policy.forwards,hits=hits,
                blocked_probes=blocked,probes=p.probes,probe_ticks=3,overrides=p.overrides,
                found=p.found,pickups=w.collected)


def receive(layout,mask,packet,m):
    world=Batch([layout])
    p=ApexReceiver(m,packet)
    commands=[]
    noise=bits(mask)
    probes=blocks=peak=0
    while world.live[0]:
        s=world.sense()
        before=p.calls
        cmd,test=p.step((s.occupancy[0]^noise).tobytes(),s.beacon[0].astype("<f4").tobytes(),
                        s.motion[0].tobytes())
        delta=p.calls-before
        peak=max(peak,delta)
        if not 1<=delta<=2 or cmd not in range(4):
            raise ValueError("reverse inference budget")
        if test:
            if world.t>=8 or probes>=2:
                raise ValueError("reverse probe budget")
            probes+=1
        commands.append("NESW"[cmd])
        hits=int(world.hits[0])
        world.step([cmd])
        blocks+=int(test and int(world.hits[0])>hits)
    if probes!=p.probes:
        raise ValueError("probe attribution mismatch")
    return dict(m=m,checkpoint=APEX,packet=packet.hex(),win=int(world.success[0]),steps=p.t,
        used=p.used,first=p.first,reject=p.reject,found=p.found,calls=p.calls,peak_calls=peak,
        probes=p.probes,probe_ticks=p.probe_ticks,overrides=p.overrides,blocked_probes=blocks,
        hits=int(world.hits[0]),path="".join(commands),bytes=0 if m in ("local","raw","column") else 4)


def wire(m,msg,mask):
    return ABSENT if m in ("raw","local","column") else encode(mask) if m=="true_mask" else msg


def simulate(g):
    d=transmit(g)
    yield d
    source=generate(g["source"])
    for r in regimes(g):
        mask=fault(g,r)
        for m in ARMS:
            packet=wire(m,bytes.fromhex(d["packet"]),mask)
            x=receive(source,mask,packet,m)
            yield dict(**x,g=g["id"],r=r,D=d["win"])


def score_apex(l,x):
    rows=l.rows
    pos=home=l.points[0]
    horizon=2*(len(rows)+len(rows[0]))
    used=False
    blocked=hits=0
    if not len(x["path"])==x["steps"] or not 1<=x["steps"]<=horizon:
        raise ValueError("reverse path length")
    for t,cmd in enumerate(x["path"]):
        dr,dc=DIRECTIONS[cmd]
        y,x0=(pos[0]+dr)%len(rows),(pos[1]+dc)%len(rows[0])
        if rows[y][x0]==".":
            pos=(y,x0)
        else:
            hits+=1
            blocked+=(x["probe_ticks"]>>t)&1
        used|=pos==l.points[1]
        delivered=used and pos==home
        if delivered and t+1!=x["steps"]:
            raise ValueError("continued after delivery")
    if (hits!=x["hits"] or blocked!=x["blocked_probes"] or x["win"]!=delivered or
        (not delivered and x["steps"]!=horizon) or x["probes"]!=x["probe_ticks"].bit_count() or
        not 0<=x["probes"]<=2 or x["probe_ticks"]>=1<<min(8,x["steps"]) or
        not x["steps"]<=x["calls"]<=2*x["steps"] or x["peak_calls"]>2):
        raise ValueError("APEX replay disagreement")


def summarise(root,groups):
    ledger=iter(verified(root))
    panels=defaultdict(list)
    source_counts=Counter()
    for g in groups:
        i=g["id"]
        d=next(ledger)
        if (d["g"]!=i or d["m"]!="PICO" or d["checkpoint"]!=CORE or d["calls"]!=d["steps"]
           or not d["path"].startswith("ES") or d["probe_ticks"]!=3 or d["probes"]!=2
           or len(d["path"])!=d["steps"] or not (d["win"] or d["steps"]==60)):
            raise ValueError("PICO sender")
        physics(load_target(g),g,d)
        msg=bytes.fromhex(d["packet"])
        if decode(msg) not in (g["mask"],None):
            raise ValueError("incorrect packet")
        source_counts.update(n=1,wins=d["win"],complete=int(msg!=ABSENT),probes=2,
            blocked_probes=d["blocked_probes"],overrides=d["overrides"],calls=d["calls"],
            complete_on_failure=int(msg!=ABSENT and not d["win"]))
        l=generate(g["source"])
        if source_hash(l)!=g["source_hash"] or l.digest!=g["native_source"]:
            raise ValueError("layout mismatch")
        for r in regimes(g):
            rows={}
            for m in ARMS:
                x=next(ledger)
                if ((x["g"],x["r"],x["m"],x["checkpoint"],x["D"])!=(i,r,m,APEX,d["win"]) or
                    x["packet"]!=wire(m,msg,fault(g,r)).hex()):
                    raise ValueError("mismatched reverse handoff")
                score_apex(l,x)
                rows[m]=x
            for m in ("trust","immediate","delayed","axis","benefit"):
                x=rows[m]
                if (msg==ABSENT or x["reject"]==0) and x["path"]!=rows["local"]["path"]:
                    raise ValueError("loss of local fallback")
            panels[r].append((g["cluster"],rows))
            if r=="structured":
                panels[g["family"]].append((g["cluster"],rows))
    if next(ledger,None) is not None:
        raise ValueError("too many rows")
    table={}
    for r,pairs in panels.items():
        table[r]={}
        for m in ARMS:
            a=[v[m] for _,v in pairs]
            b=[v["local"] for _,v in pairs]
            c=summary([x["win"] for x in a],[x["win"] for x in b])
            c.update(clusters=len({k for k,_ in pairs}),donor_wins=sum(x["D"] for x in a),
                     rejections=sum(x["reject"]>=0 for x in a),uses=sum(x["first"]>=0 for x in a),
                     **{k:sum(x[k] for x in a) for k in ("calls","steps","probes","blocked_probes",
                         "overrides","hits","bytes")})
            c["joint_pct"]=50*(c["donor_wins"]+c["left"])/c["n"]
            table[r][m]=c
    return dict(direction="PICO sends to APEX",donors=source_counts,comparisons_vs_local=table,
         cases=sum(len(v) for r,v in panels.items() if r not in ("column","row")),
         source=filehash(root/"complete.json"),verified_rows=read(root/"complete.json")["count"],
         scope="Exploratory, separate from frozen hypothesis tests, same two checkpoints.")


def run(workers=2):
    start=time.monotonic()
    prerequisites()
    spec=read(PLAN)
    if list(ARMS)!=spec["arms"]:
        raise ValueError("unexpected arms")
    groups=layouts(spec)
    path=RUNS/"supplement/reverse-inputs.json"
    if path.exists() and read(path)!=groups:
        raise ValueError("reverse groups changed")
    if not path.exists():
        dump(path,groups)
    root=execute("reverse",spec,groups,simulate,[PLAN,ROOT/"parallax/reverse.py",
                 ROOT/"parallax/reverse_policy.py"],workers)
    rec=summarise(root,groups)
    out=dump(REPORTS/"reverse.json",rec)
    mark(f"python -m parallax reverse --workers {workers}",start,[path,root/"complete.json",out],
         "python -m parallax exchange","Reverse handoff is exploratory, using independent disjoint draws.")
    print(rec["donors"])
    print({r:(k["benefit"]["left"],k["local"]["left"],k["local"]["n"])
           for r,k in rec["comparisons_vs_local"].items()})
