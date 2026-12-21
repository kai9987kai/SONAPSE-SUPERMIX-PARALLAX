"""Recount the exploratory studies directly from evidence. No PARALLAX imports.

The two AXF1 classifiers and dataset loaders are shared with the original benchmark.
The integer assignment search, choice checks and scoring equations here are separate.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, Counter
import gzip
from itertools import product, permutations
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from independent_score import (RUNS, REPORTS, ROOT, MAIN, object_sha, read_stage, require, load, sha,
                               strata, np)

EXTRA=RUNS/"supplement"
EMPTY="00000000"


def compare(ref,values,label):
    for k,v in values.items():
        e=ref[k]
        if isinstance(v,(int,float)):
            require(abs(e-v)<1e-10,f"{label} {k}, recomputed {v}, expected {e}")
        else:
            require(e==v,label+" "+k)


def check_pair(ref,a,b,label="pair"):
    require(len(a)==len(b)>0,"unpaired data")
    wins=losses=both=0
    for x,y in zip(a,b,strict=True):
        require(x in (0,1) and y in (0,1),"non-binary record")
        if x and y:
            both+=1
        elif x:
            wins+=1
        elif y:
            losses+=1
    n=len(a)
    compare(ref,dict(n=n,left=wins+both,right=losses+both,wins=wins,losses=losses,
             ties=n-wins-losses,left_pct=100*(wins+both)/n,right_pct=100*(losses+both)/n,
             delta_pp=100*(wins-losses)/n),label)


def word(mask):
    require(0<=mask<2**25,"wire encoding")
    return (mask+2**25).to_bytes(4,"little").hex()


def counter(row):
    require(row["steps"]==len(row["path"]) and all(c in "NEWS" for c in row["path"]),
            "invalid action string")
    require(row["probes"]==row["probe_ticks"].bit_count()<=2 and
            0<=row["probe_ticks"]<1<<min(row["steps"],8) and
            row["calls"]<=row["steps"]*2,"budget")


def reverse():
    root=EXTRA/"reverse"
    groups=load(EXTRA/"reverse-inputs.json")
    plan=load(ROOT/"supplement/reverse-plan.json")
    ref=load(REPORTS/"reverse.json")
    require(object_sha(groups)==load(root/"config.json")["groups"] and
            sha(root/"complete.json")==ref["source"],"reverse identity")
    seen_masks=set(load(RUNS/"fixtures.json")["masks"])
    seen_maps=set(load(RUNS/"fixtures.json")["layouts"])
    for name in ("smoke","profile","development","confirm","replication"):
        for g in load(RUNS/name/"groups.json")["groups"]:
            seen_masks.update((g["mask"],g["other"]))
            seen_maps.update((g["source_hash"],g["target_hash"]))
    clusters={}
    sample=Counter()
    donors=Counter()
    results=defaultdict(lambda:defaultdict(list))
    stream=iter(read_stage(root))
    for i,g in enumerate(groups):
        require(i==g["id"],"reverse group index")
        for h in (g["source_hash"],g["target_hash"]):
            require(h not in seen_maps,"duplicate reverse layout")
            seen_maps.add(h)
        k=g["cluster"]
        sensor=tuple(sorted([g["mask"],g["other"]]))
        if k in clusters:
            require(clusters[k]==sensor,"unrelated reverse cluster member")
        else:
            clusters[k]=sensor
            if g["family"]=="healthy":
                require(sensor==(0,0),"healthy sensors")
            else:
                require(all(x.bit_count()==5 and x not in seen_masks for x in sensor)
                        and sensor[0]!=sensor[1],"overlapping reverse device")
                seen_masks.update(sensor)
        d=next(stream)
        counter(d)
        require(d["g"]==i and d["m"]=="PICO" and d["path"][:2]=="ES" and
                d["probe_ticks"]==3 and d["packet"] in (EMPTY,word(g["mask"])) and
                d["win"]==(d["pickups"]==5),"reverse donor")
        valid=d["packet"]!=EMPTY
        donors.update(n=1,wins=d["win"],complete=int(valid),complete_on_failure=int(valid and not d["win"]),
              probes=d["probes"],blocked_probes=d["blocked_probes"],overrides=d["overrides"],calls=d["calls"])
        family=g["family"]
        conditions={"ordinary":["persistent","random"],"healthy":["healthy"]}.get(family,["structured"])
        for r in conditions:
            sample[r]+=1
            local=None
            for arm in plan["arms"]:
                x=next(stream)
                counter(x)
                require((x["m"],x["g"],x["D"],x["r"])==(arm,i,d["win"],r),"reverse pairing")
                blank=arm in ("raw","local","column")
                expected=d["packet"] if not blank else EMPTY
                if arm=="true_mask":
                    expected=word(g["other" if r in ("random","structured") else "mask"])
                require(x["packet"]==expected and x["bytes"]==4*int(not blank),"reverse wire")
                if arm=="local":
                    local=x["path"]
                if arm in ("trust","immediate","delayed","axis","benefit") and (not valid or x["reject"]==0):
                    require(x["path"]==local,"reverse fallback")
                results[r][arm].append((k,x))
                if r=="structured":
                    results[family][arm].append((k,x))
    require(next(stream,None) is None and len(groups)==960 and sum(sample.values())==1472,
            "reverse coverage")
    compare(ref["donors"],donors,"reverse donors")
    for r,methods in results.items():
        b=[x["win"] for _,x in methods["local"]]
        for m,cells in methods.items():
            v=ref["comparisons_vs_local"][r][m]
            a=[x["win"] for _,x in cells]
            check_pair(v,a,b,"reverse "+m+"/"+r)
            d=sum(x["D"] for _,x in cells)
            compare(v,dict(donor_wins=d,joint_pct=50*(sum(a)+d)/len(a),
                clusters=len({k for k,x in cells}),rejections=sum(x["reject"]>=0 for _,x in cells),
                uses=sum(x["first"]>=0 for _,x in cells),**{k:sum(x[k] for _,x in cells)
                for k in ("bytes","steps","calls","probes","overrides","hits","blocked_probes")}),
                "reverse costs")
    return dict(groups=len(groups),disjoint_layouts=len(groups)*2,device_or_healthy_units=len(clusters),
          conditions=sample,receiver_rows=sum(sample.values())*len(plan["arms"]),
          donor_counts=dict(donors),report=sha(REPORTS/"reverse.json"))


def erasure(prof):
    payload=RUNS/"erasure"/prof/"rows.jsonl.gz"
    path=REPORTS/("erasure-"+prof+".json")
    ref=load(path)
    require(sha(payload)==ref["payload"],"erasure seal")
    groups=load(RUNS/prof/"groups.json")["groups"]
    expected={g["id"] for g in groups if g["stress"] and g["family"]=="ordinary"}
    totals=defaultdict(Counter)
    rows=defaultdict(dict)
    with gzip.open(payload,"rb") as f:
        for raw in f:
            x=json.loads(raw)
            counter(x)
            m=x["m"]
            require(x["planner"] in ("frozen","frontier") and x["r"]=="missing" and
                    x["win"]==(x["pickups"]==5),"erasure study")
            key=("frontier_" if x["planner"]=="frontier" else "")+m
            require(key not in rows[x["g"]],"duplicate erasure")
            rows[x["g"]][key]=x
            for field in ("win","hits","steps","probes","calls","incomplete","unknown_moves","blocked_unknown"):
                totals[key][field]+=x[field]
    require(set(rows)==expected and len(rows)==ref["groups"] and all(len(v)==4 for v in rows.values())
            and ref["rows"]==len(rows)*4 and totals==ref["totals"],"erasure totals")
    for label,a,b in (("benefit","frontier_benefit","benefit"),("mapper","frontier_mapper","mapper"),
                      ("frontier_pair","frontier_benefit","frontier_mapper")):
        diffs=[x[a]["win"]-x[b]["win"] for x in rows.values()]
        compare(ref["contrasts"][label],dict(wins=diffs.count(1),ties=diffs.count(0),losses=diffs.count(-1),
             delta_pp=100*sum(diffs)/len(rows),paths_changed=sum(x[a]["path"]!=x[b]["path"]
             for x in rows.values())),"erasure contrast "+prof)
    return dict(groups=len(rows),rows=len(rows)*4,report=sha(path))


def short_estimate(payload):
    """Decode the E,S transcript using an independent centre-column construction."""
    data=bytes.fromhex(payload)
    x=int.from_bytes(data,"little")
    require(len(data)==11 and x<1<<81 and (x>>75)&15==9,"three-frame transcript")
    if x>>79!=3:
        return EMPTY
    frames=[[x>>(25*t+i)&1 for i in range(25)] for t in range(3)]
    result=[0]*25
    result[12]=frames[0][12]
    for i,old in ((7,12),(2,7),(17,12),(22,17)):
        result[i]=result[old]^frames[1][max(i,old)]^frames[2][min(i,old)]
    for row in range(0,25,5):
        for i,old in ((1,2),(0,1),(3,2),(4,3)):
            result[row+i]=result[row+old]^frames[0][row+max(i,old)]^frames[1][row+min(i,old)]
    return word(sum(bit<<j for j,bit in enumerate(result)))


def messages():
    root=EXTRA/"messages"
    cfg=load(root/"config.json")
    plan=load(ROOT/"supplement/message-plan.json")
    require(plan==cfg["parameters"],"packet plan")
    groups=load(RUNS/"replication/groups.json")["groups"]
    donors=load(RUNS/"replication/donors.json")
    items=list(zip(groups,donors,strict=True))
    require(object_sha(items)==cfg["groups"] and len(items)==1536,"message groups")
    require(sorted(x["shuffled_id"] for x in donors)==list(range(len(items))),"invalid shuffle")
    report=REPORTS/"message-controls.json"
    ref=load(report)
    require(sha(root/"complete.json")==ref["ledger"],"message seal")
    local={(x["g"],x["r"],x["m"]):x for x in read_stage(RUNS/"replication/locked")
           if x["m"] in ("mapper","benefit")}
    raw=iter(read_stage(root))
    rows=defaultdict(lambda:defaultdict(list))
    controls=Counter()
    for i,(g,d) in enumerate(items):
        peer=d["shuffled_id"]
        require(i==g["id"]==d["g"] and i!=peer and donors[peer]["packet"]==d["shuffled_packet"]
                and d["unrelated"].bit_count()==5 and d["unrelated"] not in (g["mask"],g["other"]),
                "misassigned control")
        short=short_estimate(d["bars"])
        require(short==d["short"] and (short==EMPTY or short==d["packet"]),"short estimate")
        wire=dict(full=d["packet"],empty=EMPTY,constant=word(0),shuffle=donors[peer]["packet"],
                  wrong5=word(d["unrelated"]),short_mask=short,transcript=short)
        for r in strata(g):
            mapper=local[i,r,"mapper"]
            rows[r]["mapper"].append(mapper)
            for arm in plan["receivers"]:
                seen={}
                for treatment in plan["messages"]:
                    x=next(raw)
                    counter(x)
                    m=arm+"/"+treatment
                    require((x["g"],x["r"],x["m"],x["D"])==(i,r,m,d["win"]) and
                            x["receiver"]==arm and x["treatment"]==treatment and
                            x["packet"]==wire[treatment] and x["bytes"]==(11 if treatment=="transcript" else 4),
                            "message treatment drift")
                    require(x["win"]==(x["pickups"]==5) and (x["win"] or x["steps"]==60),
                            "mission outcome drift")
                    if x["packet"]==EMPTY or x["reject"]==0:
                        require(x["path"]==mapper["path"],"mismatched fallback")
                    if treatment=="empty":
                        controls["identical_empty_fallback"]+=1
                    if arm=="benefit" and treatment=="full":
                        compare(local[i,r,arm],{k:v for k,v in x.items()
                                if k not in ("m","receiver","treatment")},"frozen benefits")
                        controls["replication_identical"]+=1
                    seen[treatment]=x
                    rows[r][m].append(x)
                    controls["rows"]+=1
                for k in ("path","packet","steps","win","probe_ticks","calls","hits"):
                    require(seen["short_mask"][k]==seen["transcript"][k],"equal horizon mismatch")
                controls["identical_short_paths"]+=1
    require(next(raw,None) is None and controls["rows"]==51968,"message coverage")
    compare(ref["audit"],dict(physics=controls["rows"],**{k:v for k,v in controls.items()
           if k!="rows"}),"packet controls")
    totals=defaultdict(Counter)
    for r,arms in rows.items():
        for m,v in arms.items():
            wins=sum(x["win"] for x in v)
            d=sum(x["D"] for x in v)
            n=len(v)
            compare(ref["rates"][m][r],dict(wins=wins,n=n,pct=100*wins/n),"packet rates")
            if r in MAIN:
                totals[m]["primary_pct"]+=25*wins/n
                totals[m]["primary_joint_pct"]+=12.5*(wins+d)/n
            info=dict(n=n,rejections=sum(x["reject"]>=0 for x in v),used=sum(x["used"]>0 for x in v),
                 agreements=sum(x["agree"] for x in v),visible=sum(x["door_visible"] for x in v))
            for k in ("steps","probes","calls","hits","overrides","bytes","agree_blocked","blocked_probes"):
                info[k]=sum(x[k] for x in v)
            compare(ref["costs"][m][r],info,"message costs")
    for m,values in totals.items():
        compare(ref["rates"][m],values,"message means")
    for key,table in ref["contrasts"].items():
        left,right=key.split(" - ")
        for r,arms in rows.items():
            check_pair(table[r],[x["win"] for x in arms[left]],[x["win"] for x in arms[right]],key)
        diff=totals[left]["primary_pct"]-totals[right]["primary_pct"]
        compare(table,dict(primary_delta_pp=diff,primary_joint_delta_pp=diff/2),key)
    return dict(groups=len(items),derived_short_packets=sum(d["short"]!=EMPTY for d in donors),
             complete_packets=sum(d["packet"]!=EMPTY for d in donors),counts=controls,
             regime_cells=sum(map(len,rows.values())),report=sha(report))


def assignment(speech,cameras):
    """Exact free decisions from 24 assignments and 256 itineraries in lexicographic order.

    Missing counts are one in every class. Six other factors are at most 512.
    Even the largest possible assignment sum is below 24 * 512**6 < 2**59.
    """
    n=len(speech)
    require(speech.shape==cameras.shape==(n,4,4) and
            np.all((speech.sum(2)==4).sum(1)==2) and
            np.all((speech.sum(2)==4)|(speech.sum(2)==512)) and
            np.all(cameras.sum(2)==512) and speech.min()>=1 and cameras.min()>=1,"class counts")
    words=np.array(list(product(range(4),repeat=4)))
    sums=np.zeros((n,256),np.int64)
    maxima=np.zeros_like(sums)
    # Compute directly in the observed camera ordering, without AXIOM's word-index tables.
    voice=np.ones_like(sums)
    for j in range(4):
        voice*=speech[:,j,words[:,j]]
    for permutation in permutations(range(4)):
        scores=voice.copy()
        for j,camera in enumerate(permutation):
            scores*=cameras[:,camera,words[:,j]]
        sums+=scores
        np.maximum(maxima,scores,out=maxima)
    return sums.argmax(1),maxima.argmax(1)


def flip(values,missing):
    result=values.copy()
    idx=np.arange(len(result))
    left,right=np.where(missing)[1].reshape(len(result),2).T
    result[idx,left],result[idx,right]=values[idx,right],values[idx,left]
    return result


def arr(path):
    with np.load(path,allow_pickle=False) as z:
        return {k:z[k] for k in z.files}


def exchange():
    root=EXTRA/"exchange"
    plan=load(ROOT/"supplement/exchange-plan.json")
    path=REPORTS/"exchange.json"
    ref=load(path)
    base=ROOT/"supplement/axiom"
    index=base/"source-index.json"
    require(sha(index)=="f9a3f3e9a3cf8fe4f1e806cbe941de29a371c7e55ea408ce27d446f066482e17",
            "AXIOM source inventory")
    for item in load(index):
        require(sha(base/item["path"])==item["sha256"],"AXIOM component")
    sys.path.insert(0,str(base))
    from axiom.quantisation.fixed import decode,classify
    from datasets.handwriting import population
    from datasets.utterances import corpus
    for module in ("axiom","datasets"):
        require(Path(sys.modules[module].__file__).resolve().is_relative_to(base),"shadowed AXIOM import")
    n=plan["stream_length"]*plan["train_streams"]
    require(n==2560 and ref["held_out_streams"]==[20,39] and ref["fit"]["stream_ids"]==list(range(20))
         and ref["fit"]["sha256"]==sha(root/"refit.px"),"exchange split")
    words=np.asarray(list(product(range(4),repeat=4)))
    weights=np.asarray([64,16,4,1])
    links=np.asarray(list(permutations(range(4))))
    counts=Counter()
    differences=Counter()
    for key in ("0123","6789"):
        old=arr(ROOT/f"upstream/SONAPSE-AXIOM/reports/exchange-v1/{key}.npz")
        nav=arr(root/(key+"-routes.npz"))
        require(np.array_equal(old["navigation"],nav["normal"]),"six-field replay")
        full=old["navigation"][:,0]==1
        shorter=full & (old["navigation"][:,1]<12*old["side"].astype(int))
        require(np.array_equal(nav["paid"],shorter),"price of observation")
        counts["navigation_pairs"]+=len(full)
        normal=full[n:]
        reduced=shorter[n:]
        model=decode((base/f"exports/AXIOM-FACES-{key}/model.axf").read_bytes())
        speech=classify(model.speech_model,corpus(int(key[0]),False)[0])
        visual=classify(model.visual_model,population(list(map(int,key)),train=False)[0])
        truth=old["truth"][n:]
        for j,regime in enumerate(plan["schedules"]):
            sample=arr(root/f"{key}-{regime}.npz")
            missing=old["erasures"][j]
            p=links[old["links"][j]]
            camera=old["camera_ids"][j]
            require(np.array_equal(flip(words[old["truth"]],missing)@weights,old["mirror_truth"][j])
                   and np.array_equal(old["voice_ids"][~missing],flip(old["voice_ids"],missing)[~missing]),
                   "spoken twin")
            for ids,perm in ((old["visual_ids"],p),(flip(old["visual_ids"],missing),flip(p,missing))):
                reconstructed=np.empty_like(ids)
                np.put_along_axis(reconstructed,perm,ids,axis=1)
                require(np.array_equal(camera,reconstructed),"camera twin")
            counts["free_twin_checks"]+=len(p)
            twin=old["mirror_truth"][j,n:]
            counts["held_out_decisions"]+=n
            counts["different_held_out_twins"]+=int((truth!=twin).sum())
            # Independently enumerate every possible free assignment on the held-out records.
            obs=speech[old["voice_ids"][n:]].astype(np.int64)
            obs[missing[n:]]=1
            images=visual[camera[n:]].astype(np.int64)
            for start in range(0,n,128):
                sl=slice(start,start+128)
                a,b=assignment(obs[sl],images[sl])
                require(np.array_equal(a,sample["frame_order"][sl]) and
                        np.array_equal(b,sample["joint_map_order"][sl]),"integer assignment mismatch")
                counts["enumerated_packets"]+=len(a)
            for method,number in (("frame",0),("free",3),("strict",4),("rank",5)):
                require(np.array_equal(sample[method+"_order"],old["orders"][0,j,number,n:]),
                        "archived "+method)
            frame=sample["frame_order"]
            strict=sample["strict_order"]
            other=flip(words[frame],missing[n:])@weights
            require(np.all((strict==frame)|(strict==other)),"strict orbit")
            # Rebuild the two paid actions by reading only the acquired voice.
            alternatives=[frame,strict]
            ids=np.arange(n)
            for position in np.where(missing[n:])[1].reshape(n,2).T:
                voice=speech[old["voice_ids"][n:][ids,position]]
                left=voice[ids,words[frame,position]]
                right=voice[ids,words[other,position]]
                alternatives.append(np.where(left==right,strict,np.where(left>right,frame,other)))
            outcomes={}
            checks=ref["results"][key][regime]
            compare(checks,dict(disagreement=int((frame!=strict).sum()),
                    different_twin_words=int((truth!=twin).sum())),"exchange disagreements")
            for method in plan["baselines"]:
                paid=sample[method+"_paid"]
                order=sample[method+"_order"]
                if method+"_act" in sample:
                    action=sample[method+"_act"]
                    require(action.shape==(n,) and action.min()>=0 and action.max()<=3 and
                            np.array_equal(paid,action>=2) and
                            np.array_equal(order,np.array(alternatives)[action,ids]),"receipt")
                    if method=="always_buy":
                        require(np.all(action==2),"always-buy comparator")
                    elif method=="buy_conflict":
                        require(np.array_equal(action,2*(frame!=strict)),"conflict comparator")
                    else:
                        require(not np.any(paid & (frame==strict)),"acquired on agreement")
                        differences[method]+=int(np.count_nonzero(action!=sample["buy_conflict_act"]))
                else:
                    require(not paid.any(),"charge on free control")
                correct=order==truth
                success=correct & np.where(paid,reduced,normal)
                require(np.array_equal(sample[method+"_delivered"],success),"delivery mismatch")
                outcomes[method]=success
                v=checks["vs_frame"][method]
                check_pair(v,success,(frame==truth)&normal,"exchange "+method)
                paired=(order==twin).astype(int)+correct
                if method in ("frame","strict","benefit","linear","refit","buy_conflict"):
                    expected=(frame==twin).astype(int)+(frame==truth)
                    require(np.array_equal(paired[~paid],expected[~paid]),"free twin sum")
                compare(v,dict(purchases=int(paid.sum()),voice_bytes=int(paid.sum())*416,
                       order_correct=int(correct.sum()),reduced_budget_losses=int((correct&normal&~success).sum()),
                       no_purchase_count=int((~paid).sum()),no_purchase_mirror_correct=int(((order==twin)&~paid).sum()),
                       no_purchase_paired_total=int(paired[~paid].sum()),
                       utility_at_004=100*float(success.mean())-4*float(paid.mean())),"AXIOM costs")
            for name,x in checks["paired"].items():
                a,b=name.split(" - ")
                check_pair(x,outcomes[a],outcomes[b],name)
                diff=outcomes[a].astype(float)-outcomes[b]
                require(np.allclose(x["streams_delta_pp"],100*diff.reshape(20,128).mean(1),rtol=0,atol=1e-10),
                        "per-stream score")
                require(x["extra_queries"]==int(sample[a+"_paid"].sum())-int(sample[b+"_paid"].sum()),
                        "incorrect purchase count")
            counts["conflict_queries"]+=int(sample["buy_conflict_paid"].sum())
            counts["deliveries_rescored"]+=len(outcomes)*n
        print("Verified assignment and acquisition",key,flush=True)
    return dict(counts=counts,action_differences_from_buy_conflict=differences,report=sha(path),
          shared="AXF1 seed 211 classifiers and official data loaders",
          separate="Recomputed free maximization and sum, mirror, purchase, time cost and dispatch outcomes")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true",help="save the checked secondary outcomes")
    args=cli.parse_args()
    lock=load(RUNS/"freeze/protocol.json")
    digest=lock.pop("digest")
    require(digest==object_sha(lock),"sealed experiment differs")
    for name in ("reverse","exchange","messages"):
        conf=load(EXTRA/name/"config.json")
        require(conf["lock"]==digest,"secondary lineage")
        for k,h in conf["parents"].items():
            require(sha(REPORTS/k)==h,"primary sources for diagnostic changed")
        for k,h in conf["inputs"].items():
            require(sha(ROOT/k)==h,"diagnostic engine drift")
    result=dict(schema="parallax/exploratory-recount-v1",lock=digest,
                program=sha(Path(__file__)),reader=sha(Path(__file__).with_name("independent_score.py")),
                reverse=reverse(),erasure={p:erasure(p) for p in ("development","confirm","replication")},
                exchange=exchange(),messages=messages())
    require(not any(k=="parallax" or k.startswith("parallax.") for k in sys.modules),"selector import")
    result.update(study_modules_imported=0,numpy=np.__version__)
    dest=REPORTS/"secondary-verification.json"
    if dest.exists():
        require(load(dest)==result,"secondary receipt changed")
    if args.write:
        tmp=dest.with_name(dest.name+f".{os.getpid()}.part")
        with tmp.open("xb") as out:
            out.write((json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf8"))
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp,dest)
    print("Verified",result["reverse"]["receiver_rows"],"reverse receiver trials,",
          result["exchange"]["counts"]["deliveries_rescored"],"exchange scores,",
          result["messages"]["counts"]["rows"],"matched packet trials,",
          sum(x["rows"] for x in result["erasure"].values()),"erasure trials")


if __name__=="__main__":
    main()
