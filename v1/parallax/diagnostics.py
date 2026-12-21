"""Descriptive evidence for how the fixed candidate spent moves and lost or rescued missions."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import csv
import io
import time
from .adapters import bits,pack,Courier
from .audit import read_rows,donor_check
from .io import (ROOT, RUNS, REPORTS, filehash, read, mark, dump, verify, atomic, space)
from .packet import decode, ABSENT, unpack_transcript
from .partition import records
from .traces import source,write_trace
from .worlds import Batch,generate,conditions,fault,PRIMARY


def donor_steps(g,d):
    """Restore the sender from its original map and public input bytes. No terminal sense call."""
    donor_check(g,d)
    layout=generate(g["source"])
    world=Batch([layout])
    agent=Courier()
    noise=bits(g["mask"])
    legal,physical=[],[]
    while world.live[0]:
        obs=world.sense()
        raw=obs.occupancy[0]^noise
        beacon=obs.beacon[0].astype("<f4")
        motion=obs.motion[0]
        t=agent.t
        start=world.pos[0].tolist()
        action=agent.step(raw.tobytes(),beacon.tobytes(),motion.tobytes())
        if d["path"][t]!="NESW"[action]:
            raise ValueError("mismatched courier action")
        legal.append(dict(t=t,walls=pack(raw),beacon=beacon.tolist(),motion=motion.tolist(),
              estimate=agent.encoder.cal.mask,known=agent.encoder.cal.known,cmd=action,
              rank_choice=agent.base,probe=t<2))
        world.step([action])
        pos=world.pos[0].tolist()
        physical.append(dict(t=t,before=start,after=pos,blocked=start==pos,
               collected=bool(world.collected[0]),won=bool(world.success[0])))
    result=agent.encoder.finish().hex()
    if (agent.t!=d["steps"] or int(world.success[0])!=d["win"] or
        result!=d["packet"] or agent.overrides!=d["overrides"] or int(world.hits[0])!=d["hits"]):
        raise ValueError("mismatched courier")
    return dict(ticks=legal,wire=result),dict(ticks=physical,group=g,record=d,
               map=layout.rows,points=layout.points)


def senders(profile,groups,donors):
    totals=defaultdict(Counter)
    failures={}
    examples={}
    times=Counter()
    root=RUNS/"traces"/profile/"courier"
    files={}
    for g,d in zip(groups,donors,strict=True):
        i=g["id"]
        mask=decode(bytes.fromhex(d["packet"]))
        short=decode(bytes.fromhex(d["short"]))
        obs,commands,motions=unpack_transcript(bytes.fromhex(d["bars"]))
        if d["g"]!=i or mask not in (None,g["mask"]) or short not in (None,mask):
            raise ValueError("inconsistent sender data")
        times[d["found"]]+=1
        label="complete" if mask is not None else "abstain"
        for k in ("all",g["family"]):
            totals[k].update(n=1,wins=d["win"],steps=d["steps"],probes=d["probes"],
                hits=d["hits"],overrides=d["overrides"],blocked_probes=2-sum(motions),
                complete=int(mask is not None),abstain=int(mask is None),
                early=int(short is not None),late=int(mask is not None and short is None),
                correct_on_failed_mission=int(not d["win"] and mask is not None),
                won_without_packet=int(d["win"] and mask is None))
        if not d["win"]:
            for regime in conditions(g):
                failures.setdefault(regime,i)
            examples.setdefault(g["family"]+"_"+label+"_loss",i)
        else:
            examples.setdefault(g["family"]+"_"+label+"_win",i)
    for i in sorted(set(failures.values())|set(examples.values())):
        public,audit=donor_steps(groups[i],donors[i])
        files.update(write_trace(root,f"{i:05d}",public,audit))
    path=dump(root/"index.json",dict(profile=profile,files=files,
              first_failures=failures,first_outcomes=examples,order="APEX N E S W"))
    return dict(counts=totals,first_identification=times,index=filehash(path)),path


def bucket(d,x,y,delta):
    before=x["first_L"]
    probe=bool(x["probes"])
    loss=int(delta<0)
    win=int(delta>0)
    rejection=x["reject"]
    d.update(n=1,rescue=win,loss=loss,tie=int(delta==0),both_win=int(x["win"] and y["win"]),
       both_fail=int(not x["win"] and not y["win"]),changed_trajectory=int(before>=0),
       used=int(x["first"]>=0),identification=int(x["found"]>=0),disagreement=int(x["branch_diff"]>=0),
       rejects=int(rejection>=0),immediate_reject=int(rejection==0),
       reject_after_use=int(rejection>0 and x["first"]>=0),
       never_rejected_loss=loss*int(rejection<0),lost_pre_id=loss*int(x["before_id"]>=0),
       loss_rejected_after_divergence=loss*int(0<=before<rejection),
       loss_after_probe=loss*probe,rescue_after_probe=win*probe,probe_missions=int(probe),
       branch_agreements=x["agree"],blocked_agreements=x["agree_blocked"],
       local_hits=y["hits"],hits=x["hits"],calls=x["calls"],advice_forwards=x["advice_forwards"],
       local_forwards=x["local_forwards"],steps=x["steps"],local_steps=y["steps"],
       probes=x["probes"],blocked_probes=x["blocked_probes"],passive=x["passive"],
       overrides=x["overrides"],checked=x["checks"],collisions_ge_40=int(x["hits"]>=40),
       mapper_collisions_ge_40=int(y["hits"]>=40),conflicts=x["conflicts"],
       first_difference_probe=int(before>=0 and (x["probe_ticks"]>>before)&1),
       complete_fallback=int(x["packet"]==ABSENT.hex() or rejection==0),
       full_episode_one_command=int(len(set(x["path"]))==1),
       advice_only_before_identification=int(x["first"]>=0 and
          (x["found"]<0 or x["first"]<x["found"])))


def analyse(profile):
    start=time.monotonic()
    space(True)
    path=source(profile)
    groups=records(profile)
    donors=read(RUNS/profile/"donors.json")
    donor_info,src=senders(profile,groups,donors)
    local={}
    breakdown=defaultdict(lambda:defaultdict(Counter))
    outcomes=defaultdict(lambda:defaultdict(Counter))
    leaders={}
    survival=defaultdict(Counter)
    longest={}
    stages=["local","choices"] if profile=="development" else ["locked"]
    for x in read_rows(profile,stages):
        if x["m"] not in ("mapper","benefit"):
            continue
        r,i=x["r"],x["g"]
        if x["m"]=="mapper":
            if (i,r) in local:
                raise ValueError("duplicate local")
            local[i,r]=x
            continue
        y=local.pop((i,r))
        g,d=groups[i],donors[i]
        mask=decode(bytes.fromhex(x["packet"]))
        status=("absent" if mask is None else "matches_initial" if mask==fault(g,r) else "stale")
        delta=x["win"]-y["win"]
        if (x["packet"]!=d["packet"] or x["bytes"]!=4 or y["bytes"] or
            x["calls"]!=x["steps"]+x["used"] or y["calls"]!=0):
            raise ValueError("unmatched route cost")
        if (mask is None or x["reject"]==0) and y["path"]!=x["path"]:
            raise ValueError("fallback mismatch")
        if x["first_L"]<0 and delta:
            raise ValueError("effect without movement")
        if x["branch_diff"]<0 and x["probes"]:
            raise ValueError("episode with unchecked probe")
        labels=["all",status,"source_win" if d["win"] else "source_failure",g["topology"]]
        if g["family"] in ("row","column"):
            labels.append(g["family"])
        if r=="scene":
            labels.append("opening_visible" if x["door_visible"] else "opening_unseen_at_event")
        for name in labels:
            bucket(breakdown[r][name],x,y,delta)
        outcomes[r][g["cluster"]].update(rescues=int(delta>0),losses=int(delta<0),maps=1)
        survival[r]["never" if x["reject"]<0 else str(x["reject"])]+=1
        for label,match in [
            ("rescue",delta>0),("loss",delta<0),
            ("unrevoked_loss",delta<0 and x["reject"]<0),
            ("late_rejection_loss",delta<0 and x["reject"]>x["first_L"]>=0),
            ("loss_after_probe",delta<0 and x["probes"]),
            ("rescue_after_probe",delta>0 and x["probes"]),
            ("shared_block_without_reject",delta<0 and x["agree_blocked"]>0 and x["reject"]<0)]:
            if match:
                leaders.setdefault(r,{}).setdefault(label,i)
        if delta<0:
            score=(x["hits"]-y["hits"],x["agree_blocked"],-i)
            if r not in longest or score>longest[r][0]:
                longest[r]=(score,dict(candidate=x,local=y,group=g))
    if local:
        raise ValueError("incomplete pair")
    clusters={}
    for r,c in outcomes.items():
        counter=Counter()
        for rec in c.values():
            w,l=rec["rescues"],rec["losses"]
            counter.update(clusters=1,maps=rec["maps"],any_loss=int(l>0),any_gain=int(w>0),
              both_signs=int(w*l>0),net_negative=int(l>w),net_zero=int(l==w),net_positive=int(l<w))
        clusters[r]=counter
    if profile!="development":
        stats=read(path)["contrasts"]["L"]
        for regime,x in stats.items():
            d=breakdown[regime]["all"]
            if [d[k] for k in ("rescue","loss","tie","n")]!=[x[k] for k in ("wins","losses","ties","n")]:
                raise ValueError("disagrees with audited score")
    body=dict(profile=profile,report=filehash(path),program=filehash(__file__),donors=donor_info,
              by_regime=breakdown,clusters=clusters,first_occurrences=leaders,rejection_ticks=survival,
              largest_extra_collision_losses={k:v[1] for k,v in longest.items()},
              scope="Post-treatment strata and individual examples are diagnostic only. A probe can coincide "
                    "with a task command. The matches_initial flag only concerns tick zero.")
    out=dump(REPORTS/f"diagnostics-{profile}.json",body)
    mark("python -m parallax.diagnostics --profile "+profile,start,[out,src],
         "python -m parallax studio" if profile!="development" else "python tools/provenance.py",
         "All sender failures and abstentions remain in the scored panels.")
    print(profile,donor_info["counts"]["all"],flush=True)
    return body


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--profile",choices=("development","confirm","replication"),required=True)
    analyse(cli.parse_args().profile)
