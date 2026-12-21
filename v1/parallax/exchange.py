"""AXIOM exchange follow-up on archived streams and actual AXF1 sensor counts.

The selector never receives hidden labels, indices identifying samples, schedule IDs,
world seeds, a route outcome, or the values of any erased speech before a purchase.
"""
from __future__ import annotations
import hashlib
import io
import sys
import time
from pathlib import Path

import numpy as np

from .exchange_policy import process,frozen,paid_choice
from .followup import prerequisites
from .io import (ROOT,RUNS,REPORTS,read,dump,filehash,digest,canonical,atomic,space,mark,timestamp)
from .learning import normalise,ridge,export_artifact,decode_artifact
from .statistics import summary

BASE=ROOT/"supplement"/"axiom"
ARCHIVE=ROOT/"upstream"/"SONAPSE-AXIOM"
PLAN=ROOT/"supplement"/"exchange-plan.json"
FOLDER=RUNS/"supplement"/"exchange"
PLAN_HASH="c6b39d26df4380939a5e60a7fc3d32e6d268817931e4d26aa0ba63b04d61af2d"
PIN="1817dd936a937b3bb4e17b45033b10b26e7ee896"
INDEX_HASH="f9a3f3e9a3cf8fe4f1e806cbe941de29a371c7e55ea408ce27d446f066482e17"


def components():
    if filehash(BASE/"source-index.json")!=INDEX_HASH or filehash(PLAN)!=PLAN_HASH:
        raise ValueError("unexpected supplementary design")
    for folder,name in ((BASE,"source-index.json"),(ARCHIVE,"subset.json")):
        for row in read(folder/name):
            data=(folder/row["path"]).read_bytes()
            if (row["commit"]!=PIN or digest(data)!=row["sha256"] or
                hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest()!=row["git_blob"]):
                raise ValueError("AXIOM object mismatch "+row["path"])
    if str(BASE) not in sys.path:
        sys.path.insert(0,str(BASE))
    from axiom.router import exchange as ex
    from axiom.quantisation import fixed
    from datasets.handwriting import population
    from datasets.utterances import corpus
    from environments.courier import Courier
    for key in ("axiom","environments","datasets"):
        if not Path(sys.modules[key].__file__).resolve().is_relative_to(BASE):
            raise ValueError("library shadowing")
    return ex,fixed,population,corpus,Courier


def arrays(path):
    with np.load(path,allow_pickle=False) as data:
        return {k:data[k] for k in data.files}


def save(path,items):
    if path.exists():
        old=arrays(path)
        if (set(old)!=set(items) or any(old[k].dtype!=v.dtype or not np.array_equal(
                old[k],v) for k,v in items.items())):
            raise ValueError("exchange evidence drift "+path.name)
        return path
    buf=io.BytesIO()
    np.savez_compressed(buf,**items)
    return atomic(path,buf.getvalue())


def mirror(x,missing):
    y=x.copy()
    y[missing]=x[missing].reshape(-1,2)[:,::-1].ravel()
    return y


def twin_check(data,j,ex):
    missing=data["erasures"][j]
    links=ex.PERMS[data["links"][j]]
    camera=lambda ids,p:np.take_along_axis(ids,np.argsort(p,axis=1),axis=1)
    a=camera(data["visual_ids"],links)
    b=camera(mirror(data["visual_ids"],missing),mirror(links,missing))
    if (not np.array_equal(a,data["camera_ids"][j]) or not np.array_equal(a,b)
       or not np.array_equal(data["voice_ids"][~missing],mirror(data["voice_ids"],missing)[~missing])
       or not np.array_equal(ex.flip(data["truth"],missing),data["mirror_truth"][j])):
        raise ValueError("a free observation distinguishes the constructed twin")
    return int(np.count_nonzero(data["truth"]!=data["mirror_truth"][j]))


def navigation(key,data,Courier,words):
    """Re-run the archived simulator on each true itinerary, outside recognition."""
    path=FOLDER/(key+"-routes.npz")
    if path.exists():
        original=arrays(path)
    else:
        normal=np.empty_like(data["navigation"])
        paid=np.empty(len(normal),dtype="u1")
        for j,(seed,side,truth) in enumerate(zip(data["world_seed"],data["side"],data["truth"],strict=True)):
            env=Courier(int(seed),int(side),12)
            normal[j]=env.run(words[truth])
            # One tick spent on a voice before dispatch. The gate phase starts at dispatch.
            env.limit-=1
            paid[j]=env.run(words[truth])[0]
            if j%1024==0:
                space()
        original=dict(normal=normal,paid=paid)
        if not np.array_equal(normal,data["navigation"]):
            raise ValueError("AXIOM route replay mismatch")
        save(path,original)
    normal=original["normal"]
    shortened=(normal[:,0].astype(bool)&(normal[:,1]+1<=12*data["side"].astype(int)))
    if not np.array_equal(normal,data["navigation"]) or not np.array_equal(shortened,original["paid"]):
        raise ValueError("AXIOM timing mismatch")
    return normal[:,0].astype(bool),shortened


def fit_0123(rows,seeds,length,streams):
    """Resample linked stream IDs. Held-out rows are never passed to this function."""
    if len(seeds)!=5 or len(set(seeds))!=5 or streams!=20 or length!=128:
        raise ValueError("AXIOM fitting protocol")
    train_x=[]
    train_y=[]
    by_stream=[]
    for i in range(streams):
        batch=[]
        for x,diff,y in rows:
            if len(x)!=length*streams or len(y)!=len(diff) or len(x)!=len(y):
                raise ValueError("wrong fit partition")
            for j in range(i*length,(i+1)*length):
                if not diff[j]:
                    continue
                for action in range(4):
                    batch.append(len(train_x))
                    train_x.append(normalise(x[j,action])+[64])
                    train_y.append(int(y[j,action])-int(y[j,0]))
        by_stream.append(batch)
    if not train_x or len(rows)!=4:
        raise ValueError("empty fit")
    x=np.array(train_x,float)/64
    y=np.array(train_y,float)
    weights=[]
    for seed in seeds:
        rng=np.random.default_rng(seed)
        ids=[v for j in rng.integers(streams,size=streams) for v in by_stream[j]]
        weights.append(ridge(x[ids],y[ids]))
    coeff=np.rint(np.mean(weights,axis=0)*4096).clip(-32767,32767).astype(int).tolist()
    model=dict(kind="linear",values=coeff)
    payload=export_artifact(model)
    return payload,dict(stream_ids=list(range(streams)),seeds=seeds,alphabet="0123",
        rows=len(train_y),disagreements=len(train_y)//4,positive=int((y>0).sum()),
        negative=int((y<0).sum()),bytes=len(payload),sha256=digest(payload))


def observed(data,j,speech,visual,length,ex,fixed):
    erased=data["erasures"][j]
    heard=~erased
    a=np.ones((*erased.shape,4),np.uint16)
    a[heard]=speech[data["voice_ids"][heard]]
    b=visual[data["camera_ids"][j]]
    legal=process(a,b,length,ex,fixed)
    # All five archived EX1 choices checked on the released seed. Order indices
    # are from the pinned exchange.py STORAGE dictionary.
    for k,idx in (("frame",0),("strict",4),("free",3),("rank",5)):
        if not np.array_equal(legal[k],data["orders"][0,j,idx]):
            raise ValueError(f"archived AXF1 {k} mismatch")
    for k,ref in (("state","thin"),("rank_value","ranks")):
        if not np.array_equal(legal[k],data[ref][0,j]):
            raise ValueError(f"EX1 {k} mismatch")
    # Check both a cold and a warm suffix against the batched free-observation stream.
    st=length//2
    vals=fixed.likelihood(a,b).reshape(-1,length,24)
    resumed,rank=ex.stream(vals[:,st:],legal["state"].reshape(-1,length)[:,st-1])
    if (not np.array_equal(legal["state"].reshape(-1,length)[:,st:],resumed) or
        not np.array_equal(legal["rank_value"].reshape(-1,length)[:,st:],rank)):
        raise ValueError("EX1 state-copy mismatch")
    return legal


def response_bank(legal,data,j,speech,words,normal,shorter):
    """Evaluator-only fork outcomes. These arrays never enter the free selector."""
    missing=data["erasures"][j]
    slots=np.where(missing)[1].reshape(-1,2)
    guesses=[legal["frame"],legal["strict"]]
    for s in slots.T:
        voice=speech[data["voice_ids"][np.arange(len(s)),s]]
        guesses.append(paid_choice(legal["frame"],legal["mirror"],legal["strict"],s,voice,words))
    order=np.stack(guesses,axis=1)
    delivered=(order==data["truth"][:,None])&np.stack([normal,normal,shorter,shorter],axis=1)
    return order,delivered


def report_choices(plan,legal,bank,truth,mirror_truth,normal,shorter,model,refit):
    idx=np.arange(len(truth))
    records={}
    acts={}
    for name in ("frame","strict","rank","free","joint_map"):
        records[name]=legal[name]
        acts[name]=np.full(len(truth),int(name=="strict"),dtype="u1")
    diff=legal["disagree"]
    decisions={"always_buy":np.full(len(truth),2,dtype="u1"),"buy_conflict":diff.astype("u1")*2,
               "benefit":legal["benefit"],"linear":frozen(model,legal["features"],diff),
               "refit":frozen(refit,legal["features"],diff)}
    for name,action in decisions.items():
        records[name]=bank[idx,action]
        acts[name]=action
    if set(records)!=set(plan["baselines"]):
        raise ValueError("exchange roster drift")
    payload={}
    metrics={}
    ref=(legal["frame"]==truth)&normal
    reference_pair=(legal["frame"]==truth).astype(int)+(legal["frame"]==mirror_truth).astype(int)
    for name in plan["baselines"]:
        route=records[name]
        paid=acts[name]>=2
        returned=np.where(paid,shorter,normal)
        correct=route==truth
        won=correct&returned
        mirror_match=route==mirror_truth
        paired=correct.astype(int)+mirror_match.astype(int)
        no_cost=~paid
        if name in ("frame","strict","benefit","linear","refit","buy_conflict"):
            if not np.array_equal(paired[no_cost],reference_pair[no_cost]):
                raise ValueError("strict twin sum drift")
        if name in ("benefit","linear","refit") and np.any(paid&~diff):
            raise ValueError("charged on agreement")
        payload[name+"_order"]=route
        payload[name+"_paid"]=paid
        payload[name+"_delivered"]=won
        if name in decisions:
            payload[name+"_act"]=acts[name]
        metrics[name]=dict(**summary(won,ref),order_correct=int(correct.sum()),
             purchases=int(paid.sum()),voice_bytes=int(paid.sum())*416,
             reduced_budget_losses=int((correct&normal&~returned).sum()),
             utility_at_004=100*(float(won.mean())-.04*float(paid.mean())),
             no_purchase_count=int(no_cost.sum()),no_purchase_mirror_correct=int(mirror_match[no_cost].sum()),
             no_purchase_paired_total=int(paired[no_cost].sum()))
    contrasts={}
    for name,control in (("linear","benefit"),("refit","linear"),("refit","benefit"),
            ("refit","rank"),("refit","always_buy"),("benefit","buy_conflict"),("linear","strict")):
        a=payload[name+"_delivered"]
        b=payload[control+"_delivered"]
        contrasts[name+" - "+control]=dict(**summary(a,b),
             extra_queries=metrics[name]["purchases"]-metrics[control]["purchases"],
             streams_delta_pp=(100*(a.astype(float)-b).reshape(-1,128).mean(1)).tolist())
    return payload,dict(vs_frame=metrics,paired=contrasts,
        disagreement=int(diff.sum()),different_twin_words=int((truth!=mirror_truth).sum()))


def run():
    start=time.monotonic()
    started=timestamp()
    lock,seal=prerequisites()
    if not (REPORTS/"reverse.json").exists():
        raise ValueError("finish reverse handoff first")
    ex,fixed,population,corpus,Courier=components()
    FOLDER.mkdir(exist_ok=True,parents=True)
    plan=read(PLAN)
    frozen_path=ROOT/"models/linear.px"
    model=decode_artifact(frozen_path.read_bytes())
    length=plan["stream_length"]
    boundary=length*plan["train_streams"]
    results={}
    receipts={}
    verified={}
    files=[PLAN,Path(__file__),ROOT/"parallax/exchange_policy.py",BASE/"source-index.json",frozen_path]
    design=dict(lock=lock,parents=seal,inputs={p.relative_to(ROOT).as_posix():filehash(p) for p in files})
    config=FOLDER/"config.json"
    if config.exists() and read(config)!=design:
        raise ValueError("separate the updated exchange experiment")
    if not config.exists():
        dump(config,design)
    for key in ("0123","6789"):
        space(True)
        print("Verifying AXIOM",key,flush=True)
        data=arrays(ARCHIVE/"reports"/"exchange-v1"/(key+".npz"))
        voice,y,_=corpus(int(key[0]),False)
        images,z,_=population(list(map(int,key)),train=False)
        sensor=BASE/"exports"/("AXIOM-FACES-"+key)/"model.axf"
        recognizer=fixed.decode(sensor.read_bytes())
        if (not np.array_equal(y[data["voice_ids"]],ex.WORDS[data["truth"]]) or
            not np.array_equal(z[data["visual_ids"]],ex.WORDS[data["truth"]])):
            raise ValueError("unexpected human input IDs")
        speech=fixed.classify(recognizer.speech_model,voice)
        visual=fixed.classify(recognizer.visual_model,images)
        normal,shorter=navigation(key,data,Courier,ex.WORDS)
        split=[]
        train=[]
        twins=[]
        for j,schedule in enumerate(plan["schedules"]):
            twins.append(twin_check(data,j,ex))
            public=observed(data,j,speech,visual,length,ex,fixed)
            bank,yhat=response_bank(public,data,j,speech,ex.WORDS,normal,shorter)
            if key=="0123":
                train.append((public["features"][:boundary].copy(),public["disagree"][:boundary].copy(),
                             yhat[:boundary].copy()))
            split.append(({k:a[boundary:].copy() for k,a in public.items()},bank[boundary:]))
        if key=="0123":
            raw,fit=fit_0123(train,plan["fit_seeds"],length,plan["train_streams"])
            weights=FOLDER/"refit.px"
            if weights.exists() and weights.read_bytes()!=raw:
                raise ValueError("refit drift")
            if not weights.exists():
                atomic(weights,raw)
            refit=decode_artifact(weights.read_bytes())
        verified[key]=dict(model=filehash(sensor),bytes=sensor.stat().st_size,
            samples=len(normal),camera_inputs=len(images),voice_inputs=len(voice),
            checked_free_packets=4*len(normal),different_twins=twins,normal_returns=int(normal.sum()),
            shorter_returns=int(shorter.sum()),stream_restore=True)
        results[key]={}
        for j,schedule in enumerate(plan["schedules"]):
            pub,bank=split[j]
            payload,metrics=report_choices(plan,pub,bank,data["truth"][boundary:],
                data["mirror_truth"][j,boundary:],normal[boundary:],shorter[boundary:],model,refit)
            out=save(FOLDER/f"{key}-{schedule}.npz",payload)
            receipts[out.name]=filehash(out)
            results[key][schedule]=metrics
        receipts[key+"-routes.npz"]=filehash(FOLDER/(key+"-routes.npz"))
        print(key,"exact AXF1/EX1 replay and twins checked",flush=True)
    report=dict(design=filehash(config),fit=fit,verified=verified,receipts=receipts,
                held_out_streams=[20,39],results=results,charged_voice_bytes=416,
                role="Exploratory new readout, system-specific adapter on reused AXIOM streams.")
    path=REPORTS/"exchange.json"
    if path.exists() and read(path)!=report:
        raise ValueError("AXIOM score drift")
    dump(path,report)
    if not (FOLDER/"complete.json").exists():
        dump(FOLDER/"complete.json",dict(start=started,end=timestamp(),wall_s=time.monotonic()-start,
           report=filehash(path),command="python -m parallax exchange",exceptions=[]))
    mark("python -m parallax exchange",start,[path,config,weights,FOLDER/"complete.json"],
         "python -m parallax messages --workers 2","No claim of cross-domain generality or independent evidence.")
    for key in results:
        print(key,{r:tuple(v["vs_frame"][m]["left"] for m in ("frame","benefit","linear","refit"))
                  for r,v in results[key].items()})
