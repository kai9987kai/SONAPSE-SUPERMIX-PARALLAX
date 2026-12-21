"""Case identities, never policy features. Reserve structural pairs before ordinary faults."""
import csv
from itertools import combinations
import random

from .io import PILOT, RUNS, read, dump, filehash, digest, canonical, space
from .worlds import (generate, source_hash, target, target_hash, stream, event, valid_layout)

SEEDS={"smoke":1107347,"profile":8874215,"development":9500261}
COUNTS={"smoke":8,"profile":128,"development":512}
PRIOR={"smoke":[],"profile":["smoke"],"development":["smoke","profile"],
       "confirm":["smoke","profile","development"],
       "replication":["smoke","profile","development","confirm"]}


def fixtures(layouts=False):
    masks,maps=set(),set()
    for panel,keys in (("evidence",["mask"]),("stress",["mask","changed"]),
                       ("bridge",["alias_mask"]),("twins",["mask","changed"])):
        with (PILOT/panel/"episodes.csv").open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                masks.update(int(r[key]) for key in keys)
                if layouts and "source" in r:
                    l=generate(int(r["source"]))
                    w=target(int(r["target"]))
                    if l.digest!=r["source_map"] or w.fingerprint()!=r["target_map"]:
                        raise ValueError("pilot seed/fingerprint disagreement")
                    maps.update((source_hash(l),target_hash(w,"rect")))
    return masks,maps


def pools(excluded):
    families={}
    all_structural=set()
    for name in ("row","column"):
        pairs=[]
        for p,q in combinations((0,1,3,4),2):
            cells=[5*r+c if name=="row" else 5*c+r for r in (p,q) for c in range(5)]
            toggle=sum(1<<i for i in cells)
            for five in combinations(cells,5):
                a=sum(1<<i for i in five)
                b=a^toggle
                all_structural.add(a)
                if a<b and a not in excluded and b not in excluded:
                    pairs.append((a,b))
        families[name]=pairs
    return families,all_structural


def unused(excluded, sets, name, n, rng):
    options=sorted(sets[name])
    rng.shuffle(options)
    picked=[]
    for a,b in options:
        if len(picked)==n:
            break
        if a in excluded or b in excluded:
            continue
        excluded.update((a,b))
        picked.append((a,b) if rng.getrandbits(1) else (b,a))
    if len(picked)!=n:
        raise ValueError(f"insufficient disjoint {name} identities")
    return picked


def records(profile):
    return read(RUNS/profile/"groups.json")["groups"]


def disjoint(groups, retired=(), maps=()):
    used=set(retired)
    layouts=set(maps)
    clusters={}
    pairs=set()
    ids=set()
    for g in groups:
        if g["id"] in ids:
            raise ValueError("duplicate id")
        ids.add(g["id"])
        for k in ("source_hash","target_hash"):
            sig=g[k]
            if sig in layouts:
                raise ValueError("reused layout")
            layouts.add(sig)
        a,b=g["mask"],g["other"]
        if g["family"]=="healthy":
            if a or b:
                raise ValueError("unhealthy clean")
        else:
            if a==b or a.bit_count()!=5 or b.bit_count()!=5 or (a^b)&4096:
                raise ValueError("pair invariant")
        cluster=g["cluster"]
        entry=(a,b,g["split"],g["family"])
        if cluster in clusters:
            if clusters[cluster]!=entry or g["family"] not in ("row","column"):
                raise ValueError("reversed, split or invalid mask repeat")
        else:
            if a or b:
                if a in used or b in used or tuple(sorted((a,b))) in pairs:
                    raise ValueError("shared mask or reversed pair")
                used.update((a,b))
                pairs.add(tuple(sorted((a,b))))
            clusters[cluster]=entry
    return used,layouts


def retire(profile):
    index=RUNS/"fixtures.json"
    if index.exists():
        obj=read(index)
        fm,fmap=set(obj["masks"]),set(obj["layouts"])
    else:
        fm,fmap=fixtures(True)
        dump(index,dict(masks=sorted(fm),layouts=sorted(fmap)))
    if len(fm)!=1533 or len(fmap)!=1536:
        raise ValueError("unexpected pilot exclusions")
    used,layouts=fm.copy(),fmap.copy()
    hashes={}
    for name in PRIOR[profile]:
        path=RUNS/name/"groups.json"
        if not path.exists():
            raise ValueError(f"generate the {name} cohort first")
        used,layouts=disjoint(records(name),used,layouts)
        hashes[name]=filehash(path)
    return fm,used,layouts,hashes


def generate_groups(profile,spec):
    seed=spec["seed"]
    pilot,used,layouts,prior=retire(profile)
    before=used.copy(),layouts.copy()
    families,reserved=pools(pilot)
    counts={k:len(v) for k,v in families.items()}
    if counts!={"row":478,"column":729}:
        raise ValueError("scarcity check")
    rng=random.Random(stream(seed,"structural"))
    assignments=[]
    for family in ("row","column"):
        for i,(mask,other) in enumerate(unused(used,families,family,spec[family],rng)):
            for rep in range(spec["repeats"]):
                assignments.append((family,i,rep,mask,other))
    rng=random.Random(stream(seed,"ordinary"))
    def draw(center):
        while True:
            mask=sum(1<<c for c in rng.sample(range(25),5))
            if mask in used or mask in reserved or (center is not None and mask&4096!=center):
                continue
            used.add(mask)
            return mask
    for i in range(spec["ordinary"]):
        m=draw(None)
        assignments.append(("ordinary",i,0,m,draw(m&4096)))
    assignments.extend(("healthy",i,0,0,0) for i in range(spec["healthy"]))
    random.Random(stream(seed,"layout order")).shuffle(assignments)
    groups=[]
    for gid,(family,index,rep,m,b) in enumerate(assignments):
        if not gid%64:
            space()
        cluster=f"{profile}/{family}/{index}"
        split=("validation" if index%4==3 else "train") if profile=="development" else profile
        maze=profile in ("confirm","replication") and (
             rep==spec["repeats"]-1 if family in ("row","column") else index%4==0)
        shape="maze" if maze else "rect"
        ev=stream(seed,"events",gid)
        for attempt in range(100):
            src=1+stream(seed,"source",[gid,attempt])%4294967295
            l=generate(src)
            u=source_hash(l)
            if u not in layouts:
                layouts.add(u)
                break
        else:
            raise RuntimeError("source duplication")
        for attempt in range(100):
            tgt=stream(seed,"recipient",[gid,attempt])%4294967296
            w=target(tgt,shape)
            v=target_hash(w,shape)
            if v not in layouts and w.walls[1:-1,1:-1].any():
                layouts.add(v)
                break
        else:
            raise RuntimeError("target duplication")
        if not valid_layout(w):
            raise ValueError("unreachable")
        groups.append(dict(id=gid,split=split,cluster=cluster,topology=shape,
            source=src,target=tgt,mask=m,other=b,family=family,repeat=rep,
            native_source=l.digest,source_hash=u,native_target=w.fingerprint(),target_hash=v,
            event=ev,door=event(w,ev),stress=family=="ordinary" and (index//4)%4==0))
    disjoint(groups,*before)
    return dict(profile=profile,spec=spec,prior=prior,pilot_masks=len(pilot),
                unused_after_pilot=counts,groups=groups)


def cohort(profile,spec=None,root=RUNS):
    if spec is None:
        n=COUNTS[profile]
        spec=dict(seed=SEEDS[profile],ordinary=n//2,healthy=n//4,row=n//4,column=0,repeats=1)
    path=root/profile/"groups.json"
    if not path.exists():
        data=generate_groups(profile,spec)
        dump(path,data)
        return data["groups"]
    data=read(path)
    if data["profile"]!=profile or data["spec"]!=spec:
        raise ValueError("cohort drift")
    _,used,layouts,refs=retire(profile)
    if refs!=data["prior"]:
        raise ValueError("parent cohort changed")
    disjoint(data["groups"],used,layouts)
    return data["groups"]
