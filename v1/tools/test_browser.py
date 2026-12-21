"""Optional integration tests, using only temporary headless contexts and file URLs."""
from __future__ import annotations
import argparse
import importlib.metadata
import json
import sys
from pathlib import Path
import time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import PILOT, REPORTS, filehash, verify, dump, mark, space


def open_page(browser,path,viewport,errors,blocked):
    page=browser.new_page(offline=True,viewport=viewport,reduced_motion="reduce")
    page.set_default_timeout(10000)
    page.on("pageerror",lambda ex:errors.append(str(ex)))
    page.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    page.on("request",lambda r:blocked.append(r.url) if not r.url.startswith(("data:","file:")) else None)
    page.goto(path.as_uri(),wait_until="load")
    return page


def pilot(browser,errors,blocked):
    page=open_page(browser,PILOT/"explore.html",{"width":1100,"height":850},errors,blocked)
    assert page.locator("#caseId option").count()==256
    assert page.locator("#caseId").input_value()=="26"
    page.locator("#twins").click()
    assert page.locator("#twins").get_attribute("aria-pressed")=="true"
    page.locator("#caseId").select_option("19")
    page.locator("#next").click()
    assert page.locator("#caseId").input_value()=="20"
    page.locator("#prev").click()
    assert page.locator("#caseId").input_value()=="19"
    before=page.locator("#summary").inner_text()
    page.locator("#rate").press("End")
    assert page.locator("#summary").inner_text()!=before
    assert page.locator("#percent").inner_text()=="100%"
    page.locator("#stress").click()
    assert page.locator("#stress").get_attribute("aria-pressed")=="true"
    page.close()
    return dict(panels=2,case_count=256,controls=["twins","stress","caseId","next","prev","rate"])


def check_page(browser,path,kind,preview):
    errors,blocked=[],[]
    original=pilot(browser,errors,blocked)
    page=open_page(browser,path,{"width":1400,"height":970},errors,blocked)
    page.wait_for_selector("#aMap svg")
    data=json.loads(page.locator("#data").text_content())
    assert not errors and not blocked,(errors,blocked)
    assert page.locator("#case option").count()==len(data["cases"])
    assert page.locator("#speed").input_value()=="840"
    if not preview:
        assert page.locator("#stats tbody tr").count()==6
        assert page.locator("#stats span.badge.good").count()==sum(x["passed"] for x in data["tests"].values())
        # Compare *rendered* positions with the numerical bounds. An unpositioned
        # zero reference can slide to the right edge of a right-aligned cell.
        graphics=page.locator("#stats tbody tr").evaluate_all("""rows=>rows.map(r=>{
          const track=r.querySelector(".axis").getBoundingClientRect();
          const zero=r.querySelector(".zero").getBoundingClientRect();
          const bar=r.querySelector(".barline").getBoundingClientRect();
          return [track.width,zero.left+zero.width/2-track.left,
                  bar.left-track.left,bar.right-track.left,r.cells[1].textContent,r.cells[2].textContent]
        })""")
        scale=max(1.,*(abs(x[k]) for x in data["tests"].values()
                         for k in ("lower_pp","delta_pp","threshold_pp")))+.3
        for name,coords in zip(("transfer","joint","healthy","random","structured","scene"),
                               graphics,strict=True):
            width,zero,left,right,point,lower=coords
            x=data["tests"][name]
            assert width>100 and abs(zero-width/2)<.1,(name,coords)
            assert abs(left-(1+x["lower_pp"]/scale)*width/2)<.1,(name,coords)
            assert abs(right-(1+x["delta_pp"]/scale)*width/2)<.1,(name,coords)
            assert abs(float(lower)-x["lower_pp"])<=.00501
            assert abs(float(point)-x["delta_pp"])<=.00501
        assert data["hash"]==filehash(REPORTS/"confirm-results.json")
        assert data["archive"]==filehash(ROOT/"runs/traces/confirm/index.json")
        assert data["replication"]["hash"]==filehash(REPORTS/"replication-results.json")
    assert page.locator("#outcomes tbody tr:not(.divider)").count()==len(data["rates"])
    options=page.locator("#control option").evaluate_all("options => options.map(o => o.value)")
    assert set(options)==set(data["comparisons"])-{"benefit"} and len(options)==19
    assert [data["joint"][k] for k in options]==sorted(
           (data["joint"][k] for k in options),reverse=True)
    assert page.locator("#control").input_value()==options[0]
    if not preview:
        # The extra illustration is selected from actual paired outcomes. Check its
        # link, repeated blocked agreements and URL navigation against the data.
        example,=[c for c in data["cases"] if c.get("collisionExample")]
        assert example["regime"]=="structured" and example["label"]=="loss"
        assert example["advice"]["hits"]>example["local"]["hits"]
        assert sum(x["local"]==x["donor"] and x["active"] and
           example["advice"]["positions"][i]==example["advice"]["positions"][i+1]
           for i,x in enumerate(example["ticks"]))>0
        page.locator("#collision").click()
        assert "#"+str(example["id"]) in page.locator("#mapid").inner_text()
        assert page.locator("#case").evaluate("el=>document.activeElement===el")
        page.locator("[data-label=loss]").click()
        assert "#"+str(example["id"]) not in page.locator("#mapid").inner_text()
        page.goto(path.as_uri()+f"?group={example['id']}&regime=structured&tick=7")
        assert page.locator("#tick").input_value()=="7"
        assert "#"+str(example["id"]) in page.locator("#mapid").inner_text()
    for m in options:
        page.locator("#control").select_option(m)
        values=page.locator("#methods b").all_text_contents()
        assert all(abs(float(s[:-1])-data["joint"][name])<.00501 for s,name in
                   zip(values,("benefit",m),strict=True))
        compare=page.locator("#against tbody tr").evaluate_all(
          "rows=>rows.map(row=>Array.from(row.cells,cell=>cell.textContent))")
        for row,k in zip(compare,("persistent","random","structured","scene"),strict=True):
            x=data["comparisons"][m][k]
            assert [int(v.replace(",","")) for v in row[1:7]]==[
               x[a] for a in ("n","left","right","wins","ties","losses")]
            assert abs(float(row[7])-x["delta_pp"])<.00501
    page.locator("#control").select_option("map_check")
    if not preview:
        page.locator("#replica summary").click()
        assert page.locator("#replica tbody tr").count()==6
        assert page.locator("#replica .badge.good").count()==sum(
                x["passed"] for x in data["replication"]["tests"].values())
        page.locator("#replica summary").click()
    assert page.locator(".pixel").count()==50
    for label in ("rescue","tie","loss"):
        button=page.locator('[data-label="'+label+'"]')
        button.click()
        assert button.get_attribute("aria-pressed")=="true"
        assert label in page.locator("#case option:checked").inner_text()
    # Inspect every embedded case, independent of selection order in file.
    for c in data["cases"]:
        val=page.locator("#case option").filter(has_text=f"#{c['id']} · {c['label']}").all_text_contents()
        assert val
        idx=page.evaluate("key=>cases.findIndex(c=>c.id===key.id&&c.regime===key.regime)",
                          {"id":c["id"],"regime":c["regime"]})
        page.locator("#case").select_option(str(idx))
        assert page.locator("#tick").input_value()==str(max(0,c["first"]))
        for tag,run in (("a","advice"),("b","local")):
            expected=("Win" if c[run]["win"] else "Loss")+" · "+str(c[run]["steps"])
            assert page.locator("#"+tag+"Outcome").inner_text()==expected
        assert page.locator("#wire").inner_text().replace(" ","").lower()==c["packet"]
        if c["reject"]>=0:
            page.locator("#revoke").click()
            assert page.locator("#tick").input_value()==str(c["reject"])
            assert page.locator("#status").inner_text()=="Revoked"
        if c["solved"]>=0:
            page.locator("#complete").click()
            assert int(page.locator("#tick").input_value())==c["solved"]
        if c["first"]>=0:
            page.locator("#jump").click()
            assert int(page.locator("#tick").input_value())==c["first"]
        page.locator("#tick").press("End")
        assert page.locator("#next").is_disabled() and page.locator("#status").inner_text()=="Finished"
        assert page.locator("#aDetail").inner_text().startswith(str(c["advice"]["picks"])+"/5")
        assert page.locator("#bDetail").inner_text().startswith(str(c["local"]["picks"])+"/5")
    page.locator("#tick").press("Home")
    page.locator("#next").click()
    assert page.locator("#tick").input_value()=="1"
    page.locator("#prev").click()
    assert page.locator("#tick").input_value()=="0"
    page.locator("#replaytitle").click()
    page.keyboard.press("ArrowRight")
    assert page.locator("#tick").input_value()=="1"
    page.keyboard.press("ArrowLeft")
    assert page.locator("#tick").input_value()=="0"
    page.locator("#speed").select_option("210")
    page.keyboard.press("Space")
    page.locator('#tick:not([aria-valuetext="Tick 0"])').wait_for(timeout=5000)
    page.locator("#play").click()
    assert page.locator("#play").get_attribute("aria-label")=="Play replay"
    page.locator("#ghost").uncheck()
    assert page.locator(".board polyline[stroke-dasharray]").count()==0
    page.locator("#ghost").check()
    assert page.locator(".board polyline[stroke-dasharray]").count()>0
    page.locator(".choices summary").click()
    assert page.locator("#evidence").is_visible()
    page.locator(".choices summary").click()
    for r in data["projections"]:
        page.locator("#reuse").select_option(str(r["recipients"]))
        page.locator("#alternative").select_option(r["alternative"])
        page.locator("#retention").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}",100*r["retention"])
        pair=page.locator("#projected b").all_text_contents()
        assert all(abs(float(s[:-1])-r[m])<.00501 for s,m in zip(pair,("benefit","mapper"),strict=True))
    assert page.locator("#projected").is_visible()
    for anchor in ("#projection","#results","#replay"):
        page.locator("nav a[href='"+anchor+"']").click()
        assert page.url.endswith(anchor)
    page.goto(path.as_uri())
    page.wait_for_selector("#bMap svg")
    screens=[(1400,970),(1280,720),(1024,768),(901,740),(820,1080),(680,850),(480,850),(390,844),(320,680)]
    for w,h in screens:
        page.set_viewport_size({"width":w,"height":h})
        page.evaluate("scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),w
        assert page.locator("#aMap svg").is_visible() and page.locator("#bMap svg").is_visible()
        assert page.locator("#case").is_visible()
        if w in (1400,390,1280) and kind=="chromium":
            page.screenshot(path=ROOT/".build"/f"viewer-{w}.png",full_page=w==390)
        if w==1400 and kind=="chromium":
            page.locator("#results").evaluate("el=>el.scrollIntoView()")
            page.screenshot(path=ROOT/".build"/"viewer-results.png")
        if w==390:
            page.locator("[data-label=rescue]").click()
            assert page.locator("[data-label=rescue]").get_attribute("aria-pressed")=="true"
    assert not errors and not blocked,(errors,blocked)
    page.close()
    return dict(browser=kind,version=browser.version,pilot=original,examples=len(data["cases"]),
       local_file=True,offline=True,errors=errors,external_requests=blocked,viewports=screens,
       projections=len(data["projections"]),reduced_motion=True,keyboard=True,controls=len(options),
        checked=["full routes","case selection","outcome jumps","tick slider","rejection","divergence",
                "solve","playback","speed","steps","details","score table","projection inputs","sections"]+
                ([] if preview else ["deep link","blocked agreement","zero marker","bound geometry"]))


def run():
    cli=argparse.ArgumentParser()
    cli.add_argument("--preview",action="store_true")
    cli.add_argument("--browser",action="append",choices=("chromium","chrome","msedge","firefox","webkit"))
    args=cli.parse_args()
    if not __debug__:
        raise RuntimeError("Do not disable assertions for the integration suite")
    start=time.monotonic()
    space(True)
    verify()
    path=ROOT/(".build/development.html" if args.preview else "studio/index.html")
    result=[]
    with sync_playwright() as p:
        for name in (args.browser or ["chromium"]):
            api=getattr(p,name,None) if name not in ("chrome","msedge") else p.chromium
            config={"channel":name} if name in ("chrome","msedge") else {}
            browser=api.launch(headless=True,**config)
            try:
                result.append(check_page(browser,path,name,args.preview))
                print(name,browser.version,"passed",flush=True)
            finally:
                browser.close()
    verify()
    out=dump(ROOT/(".build/preview-qa.json" if args.preview else "reports/browser.json"),
        dict(viewer=filehash(path),pilot_viewer=filehash(PILOT/"explore.html"),
             playwright=importlib.metadata.version("playwright"),checks=result))
    if not args.preview:
        mark("python tools/test_browser.py "+" ".join(sys.argv[1:]),start,[out],
             "python -m unittest discover -s tests -v","Browser QA used temporary offline contexts.")


if __name__=="__main__":
    run()
