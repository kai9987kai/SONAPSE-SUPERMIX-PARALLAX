"""Build one offline report from verified local evidence, without external assets."""
from __future__ import annotations
import time

from .io import ROOT,REPORTS,RUNS,atomic,canonical,read,filehash,dump,mark,space
from .traces import source,regenerate


def scores(profile):
    path=source(profile)
    x=read(path)
    if profile=="development":
        from .partition import records
        from .audit import read_rows
        from .statistics import Panel,projections,factorial,PRIMARY
        groups=records(profile)
        names=read(ROOT/"configs/confirm.json")["methods"]
        p=Panel(groups,(row for row in read_rows(profile,["local","history","choices","learned"])
                    if groups[row["g"]]["split"]=="validation" and row["m"] in names))
        rates={r:p.paired("benefit","mapper",r) for r in p.regimes}
        return dict(profile="Validation",groups=len(p.donors),tests={},rates=rates,hash=filehash(path),
             comparisons={m:{r:p.paired("benefit",m,r) for r in PRIMARY} for m in names},
             joint={m:sum(p.paired(m,"mapper",r)["joint_left_pct"] for r in PRIMARY)/4 for m in names},
             factorial=factorial(p),
             projections=projections(p,"benefit","mapper","mapper"),lock=None)
    return dict(profile="Confirmation" if profile=="confirm" else "Internal replication",
        groups=x["groups"],episodes=x["episodes"],tests=x["tests"],rates=x["contrasts"]["L"],
        projections=x["projections"],lock=x["lock"],hash=filehash(path),draws=x["draws"],
        joint=x["primary_joint_pct"],factorial=x["factorial"],passed=x["statistical_pass"],
        comparisons={m:{r:v[r] for r in ("persistent","random","structured","scene")}
                     for m,v in x["comparisons"].items()})


def build(profile="confirm"):
    start=time.monotonic()
    space(True)
    stats=scores(profile)
    path,cases=regenerate(profile)
    payload=dict(**stats,cases=cases,archive=filehash(path),replication=None)
    if profile=="confirm" and (REPORTS/"replication-results.json").exists():
        payload["replication"]=scores("replication")
    folder=ROOT/"studio"
    template=(folder/"template.html").read_text("utf8")
    for token,content in (("<!--STYLE-->",(folder/"studio.css").read_text("utf8")),
        ("<!--SCRIPT-->",(folder/"studio.js").read_text("utf8")),
        ("<!--DATA-->",canonical(payload).decode().replace("<",r"\u003c"))):
        if template.count(token)!=1:
            raise ValueError("missing or duplicate marker "+token)
        template=template.replace(token,content)
    dest=folder/"index.html" if profile=="confirm" else ROOT/".build"/(profile+".html")
    target=atomic(dest,template)
    entry=dict(profile=profile,cases=len(cases),cohort=payload["hash"],trace_index=filehash(path),
         data=filehash(target),html_bytes=dest.stat().st_size,source={p:filehash(folder/p) for p
                     in ("template.html","studio.css","studio.js")})
    if profile=="confirm":
        index=dump(REPORTS/"studio.json",entry)
        mark("python -m parallax studio",start,[index,path,target],"python tools/test_browser.py",
            "Illustrative matched trajectories are distinct from the full observed outcome table.")
    print(target,entry["html_bytes"],"bytes",len(cases),"verified matched examples")
    return entry


if __name__=="__main__":
    build()
