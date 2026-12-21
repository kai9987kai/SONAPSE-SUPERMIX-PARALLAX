"""Descriptive follow-up on development only. Never updates the sealed selectors."""
from collections import Counter, defaultdict
import time

import numpy as np

from .adapters import bits
from .audit import read_rows
from .controls import LARGE, filter_for, optional_source
from .evidence import NEAR
from .io import ROOT, RUNS, REPORTS, mark, read, dump, filehash, verify
from .jobs import unpack
from .packet import encode
from .paired import controller
from .partition import records
from .statistics import Panel
from .worlds import PRIMARY


def storage():
    """Count the arrays backing the exact Python reference and its own storage convention."""
    data={}
    for method in ("c548", *LARGE, "column"):
        obj=(filter_for(method) if method!="column" else
             optional_source(method).ColumnCalibration(1))
        arrays={k:v.nbytes for k,v in vars(obj).items() if isinstance(v,np.ndarray)}
        if hasattr(obj,"memory_bytes"):
            components=obj.memory_bytes()
        elif method=="column":
            components={"state_arrays":sum(arrays.values())}
        else:
            state=obj.state_bytes
            components={"declared_state":state() if callable(state) else state}
        data[method]=dict(components=components,reported_bytes=sum(components.values()),
            reset_direct_array_payload=sum(arrays.values()),arrays=arrays,
            class_name=type(obj).__name__,executed_motion=method=="column",
            selection_candidate=method=="c548")
    return data


def exits():
    """One deliberately selected, geometrically valid first frame with two resource positions."""
    walls,mask=395329,526412
    raw=walls^mask
    result=dict(walls_audit=walls,raw=raw,wire=encode(mask).hex(),examples=[])
    for i in (1,2):
        if walls>>i&1 or i==12 or mask.bit_count()!=5:
            raise ValueError("bad constructed fixture")
        obs=np.zeros(55,dtype="<f4")
        obs[:25]=bits(raw)
        obs[25+i]=1
        c=controller("benefit","mapper")
        c.reset(encode(mask))
        c.step(obs.tobytes())
        info=c.log
        result["examples"].append(dict(resource=i,**{k:info[k] for k in
             ("local_gru","donor","cmd","probe","remaining","why","choices")}))
    a,b=result["examples"]
    if not (a["probe"] and a["cmd"]==a["donor"] and not b["probe"] and
            b["local_gru"]==b["donor"] and a["cmd"]==b["cmd"]):
        raise ValueError("fixture no longer isolates debit from physical motion")
    return result


def fork_costs():
    """Inspect the first training fork per episode only. No new counterfactual labels."""
    root=RUNS/"development"/"forks"
    index=read(REPORTS/"headroom.json")
    files=sorted(root.glob("*.jsonl.gz"))
    if [filehash(p) for p in files]!=index["shards"]:
        raise ValueError("training labels changed")
    stats=defaultdict(Counter)
    examples={}
    for f in files:
        for item in unpack(f):
            z=item["sample"]
            if z is None:
                continue
            choices=z["outcomes"]
            chosen=choices[z["rule_i"]]
            checks=[v for v in choices[:4] if v["probe"]]
            normal=[v for v in choices[:4] if not v["probe"]]
            loss=not chosen["win"]
            probe=chosen["probe"]
            flags=dict(sampled=True,checked=probe,
                       debit_on_task=probe and chosen["action"] in (z["donor"],z["local"]),
                       check_lost_vs_task=probe and loss and any(v["win"] for v in normal),
                       check_won_when_tasks_lost=probe and not loss and not any(v["win"] for v in normal),
                       no_check_lost_check_could_win=not probe and loss and any(v["win"] for v in checks),
                       only_probe_could_win=not probe and loss and not any(v["win"] for v in normal)
                                            and any(v["win"] for v in checks),
                       missed_forced_check=not probe and loss and all(v["win"] for v in checks),
                       task_win_at_fewer_steps=probe and not loss and any(
                               v["win"] and v["steps"]<chosen["steps"] for v in normal))
            for name,value in flags.items():
                for reg in ("all",z["r"]):
                    stats[reg][name]+=int(value)
                if value and name not in examples:
                    examples[name]={k:z[k] for k in ("g","r","t","rule_i","local","donor","outcomes")}
    if stats["all"]["sampled"]!=index["sampled"]:
        raise ValueError("fork count drift")
    return dict(counts=stats,first_examples=examples)


def analyse():
    start=time.monotonic()
    verify()
    groups=records("development")
    panel=Panel(groups,(x for x in read_rows("development")
                        if groups[x["g"]]["split"]=="validation"))
    comparisons=(("benefit","mapper"),("map_hint","mapper"),("map_check","mapper"),
        ("benefit","map_hint"),("benefit","task_first"),("benefit","axis"),("axis","ignorant"),
        ("axis","empty"),("axis","constant"),("axis","shuffle"),("axis","wrong5"),
        ("axis","short_mask"),("short_mask","transcript"),("I2","reset"),("I2","replay4"),
        ("D2","preactive"),("wait2","mapper"),("D1","compatible"),
        ("linear","shuffled"),("linear","prior"),("linear","benefit"),
        *((m,"mapper") for m in ("c548",*LARGE)))
    result={}
    for a,b in comparisons:
        result[f"{a} - {b}"]={r:panel.paired(a,b,r) for r in sorted(panel.regimes)
                              if (a,r) in panel.by and (b,r) in panel.by}
    table=panel.win_rates()
    rates={k:v["primary_pct"] for k,v in table.items() if "primary_pct" in v}
    # Raw packets and the matched-horizon mask may differ in length, never in commands.
    pairs={}
    replay=Counter()
    for x in read_rows("development",["choices"]):
        k=x["g"],x["r"]
        if x["m"]=="short_mask":
            pairs[k]=x
        elif x["m"]=="transcript":
            y=pairs.pop(k)
            if x["packet"]!=y["packet"] or x["path"]!=y["path"] or x["bytes"]!=11 or y["bytes"]!=4:
                raise ValueError("short transcript mismatch")
            replay["same_commands"]+=1
        elif x["m"]=="replay4":
            extra=min(x["reject"],4) if x["first"]>=0 and x["reject"]>=0 else 0
            if x["calls"]!=x["steps"]+extra:
                raise ValueError("replay cost disagreement")
            replay.update(episodes=1,restores=int(extra>0),replayed_frames=extra,
                          steps=x["steps"],total_calls=x["calls"])
    if pairs:
        raise ValueError("unpaired short transcripts")
    payload=dict(scope="Exploratory development. Outcomes on validation, fork diagnostics on training.",
        arrays_note="Direct ndarray payload at reset omits Python, list and object overhead. "
           "Upstream byte declarations use different conventions. No native parity implied here.",
        filters=storage(),exits=exits(),training=fork_costs(),all_development_replay=replay,
        validation_primary_pct=rates,validation_pairs=result,
        validation_costs={m:{r:dict(panel.costs[m,r]) for r in PRIMARY}
               for m in sorted(panel.methods)},
        parent=filehash(REPORTS/"development-audit.json"))
    path=dump(REPORTS/"attribution.json",payload)
    mark("python -m parallax.lineage",start,[path],
        "python -m parallax run --profile confirm --frozen --resume --workers 3",
        "The validation comparisons and training forks are descriptive.")
    print({m:round(rates[m],4) for m in ("mapper","benefit","c548",*LARGE)})
    print(payload["training"]["counts"]["all"],replay)


if __name__=="__main__":
    analyse()
