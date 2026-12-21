"""Offline check of every displayed replay frame against the archived agent and physical logs.

Playwright is optional. This test exercises the actual case menu and slider events,
then reads the SVG and text. It never reads the viewer's embedded data object.
"""
from __future__ import annotations
import argparse
from collections import Counter
import gzip
import importlib.metadata
import json
from pathlib import Path
import struct
import sys
import time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import RUNS,REPORTS,filehash,digest,read,dump,mark,space,verify,timestamp
from tools.release import require

FOLDER=RUNS/"traces/confirm"
HTML=ROOT/"studio/index.html"
OUT=REPORTS/"viewer-frames.json"
NAMES=("North","South","West","East")
REASONS={"agree":"The two proposals agree.","corrected task move":"The packet branch chose the task move.",
         "test disputed exit":"A diagnostic move tests a disputed exit.","local task move":"The local policy proposed",
         "revoked":"Evidence rejected the packet","local solution":"The local mask is complete.",
         "local":"The local mapper chooses"}
LABELS={"persistent":"Retained sensor","random":"Random replacement","structured":"Structured swap",
        "scene":"Wall opening","healthy":"Healthy","stale_healthy":"Stale on healthy","delay":"One-tick delay",
        "missing":"Missing cells","flicker":"Intermittent flips","false_wall":"False walls",
        "mid_swap":"Mid-mission swap"}

RENDER=r"""prefix=>{
    const find=s=>document.querySelector(s);
    const menu=find("#case"), matches=Array.from(menu.options).filter(o=>o.text.startsWith(prefix));
    if(matches.length!==1)throw Error("Menu "+prefix);
    menu.value=matches[0].value;
    menu.dispatchEvent(new Event("change"));
    const slider=find("#tick"), frames=[];
    const texts=(s)=>Array.from(document.querySelectorAll(s),x=>x.textContent);
    function board(id){
        const svg=find("#"+id+"Map svg"), obj=svg.lastElementChild;
        const wall=Array.from(svg.querySelectorAll('rect[fill="#34465a"]'),r=>
            [(+r.getAttribute("y")-1.25)/24,(+r.getAttribute("x")-1.25)/24]);
        const route=svg.querySelector('polyline:not([stroke-dasharray])').getAttribute("points");
        const move=obj.querySelector("path");
        return {wall:wall,position:obj.getAttribute("transform"),route:route,
            collected:svg.querySelectorAll('circle[fill="#896e46"]').length,
            remaining:svg.querySelectorAll('path[fill="#ffbf69"]').length,
            rotate:move?move.getAttribute("transform"):null,summary:svg.getAttribute("aria-label")};
    }
    const patch=(s)=>Array.from(document.querySelectorAll(s+" .pixel"),el=>{
        if(el.classList.contains("blank"))return "-";
        return (el.textContent==="?"?"?":el.classList.contains("full")?"1":"0")+
            (el.classList.contains("changed")?"*":"")+(el.textContent==="◆"?"R":"");
    });
    for(let i=0;i<=Number(slider.max);i++){
        slider.value=String(i);
        slider.dispatchEvent(new Event("input"));
        frames.push({a:board("a"),b:board("b"),status:find("#status").textContent,
            wire:find("#wire").textContent.replace(/\s/g,"").toLowerCase(),raw:patch("#raw"),
            corrected:patch("#corrected"),proposals:texts("#proposals b"),
            budget:texts("#budget b"),reason:find("#reason").textContent,
            evidence:find("#evidence").textContent,truth:find("#truth").textContent,
            rank:Array.from(document.querySelectorAll("#evidence tbody tr"),r=>Array.from(r.cells).slice(1).map(c=>+c.textContent))});
    }
    return frames;
}"""


def load(index,example,method,kind):
    name=f"{example['group']:05d}-{example['regime']}-{method}.{kind}.json.gz"
    data=(FOLDER/name).read_bytes()
    require(digest(data)==index["files"][name],"frame reference hash "+name)
    return json.loads(gzip.decompress(data))


def xy(p):
    y,x=p
    return 24*x+12,24*y+12


def check_board(label,screen,record,i):
    path=record["record"]["path"]
    cur=min(i,len(path))
    events=record["ticks"][:cur]
    route=[record["start"]]+[t["next"] for t in events]
    x,y=xy(route[-1])
    door=record["door"]
    gone=door[1:] if door and cur>=door[0] and len(path)>door[0] else None
    walls=[[r,c] for r,row in enumerate(record["walls"]) for c,b in enumerate(row)
           if b and [r,c]!=gone]
    collected=sum(int(t["picked"]) for t in events)
    rotation=None
    action="Finished"
    if cur<len(path):
        a="NSWE".index(path[cur])
        rotation="rotate(%d)"%(0,180,270,90)[a]
        action=NAMES[a]+(", blocked" if record["ticks"][cur]["blocked"] else ", moves")
    require(screen["wall"]==walls,label+" displayed walls")
    require(screen["position"]==f"translate({x} {y})" and screen["rotate"]==rotation,label+" rendered pose")
    require(screen["route"]==" ".join("%d,%d"%xy(p) for p in route),label+" route prefix")
    require(screen["collected"]==collected and screen["remaining"]==len(record["resources"])-collected,
            label+" resources")
    r,c=route[-1]
    require(screen["summary"].endswith(f"row {r+1}, column {c+1}, {collected} of 5 collected. {action}."),
            label+" accessible map description")


def sensor(obs,hint):
    if obs is None:
        return ["-"]*25
    values=struct.unpack("<55f",bytes.fromhex(obs))
    out=[]
    for i,v in enumerate(values[:25]):
        difference=bool(hint>>i&1) and v!=-1
        cell="?" if v==-1 else str(int(v)^int(difference))
        if difference:
            cell+="*"
        if values[i+25] and i!=12 and v!=-1:
            cell+="R"
        out.append(cell)
    return out


def check_tick(label,screen,agent,audit,t):
    packet=agent["packet"]
    require(screen["wire"]==packet,label+" transmitter")
    word=int.from_bytes(bytes.fromhex(packet),"little")
    truth=audit["mask_after"] if t>=8 else audit["mask_before"]
    require(f"Target 0x{truth:07X}." in screen["truth"],label+" audit mask")
    live=t<len(agent["ticks"])
    x=agent["ticks"][t] if live else None
    raw=sensor(x["obs"],0) if live else ["-"]*25
    corrected=sensor(x["obs"],word) if live and x["active"] else ["-"]*25
    require(screen["raw"]==raw,label+" raw observations")
    require(screen["corrected"]==corrected,label+" corrected observations")
    if live:
        status=("Revoked" if x["revoked"] else "Abstained" if not word else "In use" if x["active"]
                else "Local solve" if x["mask"] is not None else "Idle")
        status_names=("no axis","vertical","horizontal","both axes")
        expected=f"{x['known'].bit_count()}/25 anchored bits · {status_names[x['axes']]} · {x['diagnosis']}."
        require(expected in screen["evidence"] and ("Mapper on this path · "+NAMES[x['fallback']]+".") in
                screen["evidence"],label+" displayed evidence")
        require(screen["reason"].startswith(NAMES[x["cmd"]]+" · "+REASONS[x["why"]]),label+" reason")
        require(screen["rank"]==[[c["probability"],c["relevant"],c["gain"],c["cost"]]
                for c in x["choices"] or []],label+" diagnostic scores")
    else:
        status="Finished"
        require(not screen["rank"] and "terminal state" in screen["reason"],label+" terminal")
    require(screen["status"]==status,label+" wire status")
    remaining=2-sum(a["probe"] for a in agent["ticks"][:t+1])
    require(screen["budget"]==[str(60-t if live else 0),f"{remaining} / 2",str(x["calls"] if live else 0)],
            label+" displayed costs")
    proposals=[x[k] for k in ("local_gru","donor","cmd")] if live else [None]*3
    expected=["–Idle" if a is None else "↑↓←→"[a]+NAMES[a] for a in proposals]
    require(screen["proposals"]==expected,label+" local, corrected or final action")


def run(browser,index):
    errors=[]
    page=browser.new_page(offline=True,reduced_motion="reduce",viewport={"width":1240,"height":850})
    page.on("pageerror",lambda ex:errors.append(str(ex)))
    page.on("console",lambda message:errors.append(message.text) if message.type=="error" else None)
    page.on("request",lambda req:errors.append("unexpected external request") if
            not req.url.startswith(("file:","data:")) else None)
    page.goto(HTML.as_uri())
    counts=Counter()
    for e in index["examples"]:
        a=load(index,e,"benefit","audit")
        b=load(index,e,"mapper","audit")
        agent=load(index,e,"benefit","agent")
        prefix=LABELS[e["regime"]]+f" · #{e['group']} · "+e["label"]
        frames=page.evaluate(RENDER,prefix)
        require(len(frames)==max(len(a["ticks"]),len(b["ticks"]))+1,prefix+" selector range")
        for t,screen in enumerate(frames):
            label=prefix+f" tick {t}"
            check_board(label+" candidate",screen["a"],a,t)
            check_board(label+" mapper",screen["b"],b,t)
            check_tick(label,screen,agent,a,t)
        counts.update(examples=1,frames=len(frames),maps=2*len(frames),sensor_cells=50*len(frames),
                      candidate_actions=len(a["ticks"]),mapper_actions=len(b["ticks"]))
    page.close()
    require(not errors,str(errors)[:200])
    return dict(version=browser.version,counts=dict(counts),errors=errors,offline=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--browser",action="append",choices=("chrome","chromium","msedge","webkit","firefox"))
    cli.add_argument("--record",action="store_true")
    args=cli.parse_args()
    space(True)
    verify()
    started=timestamp()
    t=time.monotonic()
    idx=FOLDER/"index.json"
    index=read(idx)
    require(index["report"]==filehash(REPORTS/"confirm-results.json"),"cohort")
    results={}
    with sync_playwright() as api:
        for name in args.browser or ["chromium"]:
            target=api.chromium if name in ("chrome","msedge") else getattr(api,name)
            browser=target.launch(headless=True,**({"channel":name} if name in ("chrome","msedge") else {}))
            try:
                results[name]=run(browser,index)
                print(name,results[name],flush=True)
            finally:
                browser.close()
    if args.record:
        require(not OUT.exists(),"frame test receipt already exists")
        dump(OUT,dict(schema="parallax/frames-v1",viewer=filehash(HTML),index=filehash(idx),
            program=filehash(__file__),started=started,ended=timestamp(),checks=results,
            playwright=importlib.metadata.version("playwright"),
            scope="Every slider position, including terminal displays. Repeated end poses and inactive sensor cells included."))
        mark("python -B tools/framecheck.py "+" ".join(sys.argv[1:]),t,[OUT],
             "python -B tools/verify_replays.py","Browser checks are independent of the promotion decision.")


if __name__=="__main__":
    main()
