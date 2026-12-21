"""External instrumentation of the archived algorithms, deliberately kept out of v1."""
import csv
import sys
import time

from .io import PILOT, REPORTS, RUNS, atomic, dump, mark, verify


def replay(panel, case, both=True):
    start = time.monotonic()
    verify()
    if panel not in ("stress","twins"):
        raise ValueError(panel)
    sys.path.insert(0,str(PILOT))
    import pilot as p
    import challenge
    import bridge
    import numpy as np
    with (PILOT / panel / "episodes.csv").open(encoding="utf8") as f:
        row, = (r for r in csv.DictReader(f) if int(r["case"]) == case)
    seed = int(row["target"])
    layout = p.generate(int(row["source"]))
    if layout.digest != row["source_map"] or p.GridWorld(seed).fingerprint() != row["target_map"]:
        raise ValueError("map mismatch")
    base = int(row["mask"])
    sender = p.Agent(PILOT/"apex/w4.apex",p.APEX_HASH)
    donor = p.donor(sender,layout,p.bits(base),"fixed")
    packet = bytes.fromhex(donor["sent"])
    fields = {"d_"+k:v for k,v in donor.items()} if panel == "stress" else {
        "sent": donor["sent"], "donor_win":donor["win"]}
    policy = p.GRUAgent.from_file(PILOT/"ascent/core28_v1.pico")
    traces, audit = {}, {}
    names = ("self","self_L","trust","revoke","verify") if panel == "stress" else (
        "self_L","trust","revoke","verify","bridge")
    summaries = []
    for condition in (("same","changed") if both else ("same",)):
        fault = p.bits(base if condition=="same" else int(row["changed"]))
        for mode in names:
            key = condition + "_" + mode
            w = p.GridWorld(seed)
            policy.reset()
            cal = p.Overlap()
            hint = p.decode(packet) if mode not in ("self","self_L") else None
            last, accepted, checked, used, rejected, overrides = None, False, False, False, -1, 0
            steps = traces[key] = []
            truth = audit[key] = []
            while not w.done:
                t, pos = w.t, w.pos
                x = w.obs()
                raw = x[:25].astype(np.int8) ^ fault
                moved = last is not None and tuple(raw) != cal.prev
                delta = p.ACTIONS[last] if moved else (0,0)
                comp = None if not moved or hint is None else challenge.compatible(
                    cal.prev,raw,delta,hint)
                center = hint is not None and int(raw[12]) != ((hint>>12)&1)
                if mode=="bridge" and t==1:
                    accepted = bool(comp and not center)
                if mode in ("revoke","verify") and hint is not None:
                    if center or comp is False:
                        hint, rejected = None, t
                    elif moved:
                        checked = True
                cal.push(raw,delta)
                use = hint is not None and (accepted if mode=="bridge" else
                      mode!="verify" or checked)
                used |= use
                repair = hint if use else cal.mask
                x[:25] = raw if repair is None else raw ^ p.bits(repair)
                base_cmd = int(policy.step(x)[0])
                probe = t<2 and (mode=="self_L" or (mode=="bridge" and not accepted))
                act = (3,1)[t] if probe else base_cmd
                overrides += int(base_cmd!=act)
                reason = ("scheduled east" if t==0 else "scheduled south") if probe else (
                    "east check accepted, locked" if mode=="bridge" and use else
                    "reject on contradiction" if t==rejected else
                    "use hint, translated overlap agrees" if use and comp else
                    "use hint, no informative translation" if use else
                    "local mask identified" if repair is not None else
                    "wait for translation" if hint is not None else "uncalibrated local")
                steps.append(dict(t=t,raw=p.code(raw),resources=p.code(x[25:50]),previous=last,
                             pickup=int(x[54]),changed_patch=moved,compatible=comp,
                             axes=sorted(cal.axes),local=cal.mask,hint_applied=use,repair=repair,
                             logits=policy.logits[0].tolist(),base=base_cmd,cmd=act,reason=reason))
                w.step(act)
                truth.append(dict(t=t,pos=list(map(int,pos)),next=list(map(int,w.pos)),
                             blocked=w.pos==pos,collected=w.collected))
                last=act
            result = dict(win=int(w.success),steps=w.t,used=int(used),
                          rejected_at=rejected,overrides=overrides)
            if mode == "bridge":
                if bridge.receiver(policy,seed,fault,packet) != (result["win"],result["used"]):
                    raise ValueError("bridge drift")
            elif challenge.run(policy,seed,fault,packet,mode) != result:
                raise ValueError("challenge drift")
            for k,v in result.items():
                if key+"_"+k in row:
                    fields[key+"_"+k]=v
            summaries.append(dict(method=key,**result,blocked=sum(e["blocked"] for e in truth),
                                  pickups=w.collected))
    for k,v in fields.items():
        if str(v)!=row[k]:
            raise ValueError(f"first differing field {k}: {row[k]} vs {v}")
    folder=RUNS/"replays"/f"{panel}-{case}"
    outputs=[dump(folder/"policy.json",traces),
             dump(folder/"audit.json",dict(source=int(row["source"]),target=seed,donor=donor,
                  mask=base,changed=int(row["changed"]),truth=audit,source_map=layout.digest,
                  target_map=row["target_map"])),
             dump(folder/"summary.json",dict(checks=len(fields),outcomes=summaries))]
    text=[f"# Legacy {panel} case {case}", "",
          f"Source {layout.seed} → target {seed}. Courier win {donor['win']}, "
          f"packet {packet.hex()}. All {len(fields)} recorded outcome fields agree.",
          "", "PICO command order is N, S, W, E. Coordinates and collisions below are for audit only.",
          "", "| Sensor and policy | Win | Steps | Pickups | Blocked | Rejection tick |",
          "|---|---:|---:|---:|---:|---:|"]
    for r in summaries:
        text.append("| {method} | {win} | {steps} | {pickups} | {blocked} | {rejected_at} |".format(**r))
    for key in traces:
        text.extend(["",f"## {key}","",
                     "| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |",
                     "|---:|---|---|---|---|---|---|---:|"])
        for x,y in zip(traces[key],audit[key],strict=True):
            local = "—" if x["local"] is None else f"{x['local']:07x}"
            text.append(f"| {x['t']} | {x['raw']:07x} | {local} | "
                        f"{'NSWE'[x['base']]} → {'NSWE'[x['cmd']]} | {x['reason']} | "
                        f"{y['next']} | {int(y['blocked'])} | {y['collected']} |")
    outputs.append(atomic(REPORTS/f"{panel}-{case}.md","\n".join(text)+"\n"))
    mark(f"python -m parallax replay --panel {panel} --case {case}"+(" --both" if both else ""),
         start, outputs, "python -m parallax replay --panel twins --case 19 --both" if panel=="stress"
         else "python -m parallax run --profile smoke", "Legacy fallback is a fixture only.")
    print(panel,case,len(fields),"fields matched",summaries)
