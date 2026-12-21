"""Exercise alternate physics, explicit unknown cells and the package boundary."""
from __future__ import annotations
import tempfile
from pathlib import Path
import unittest

from parallax.io import ROOT,RUNS,read,filehash
from parallax.partition import records
from parallax.worlds import Timeline,load_target,conditions,target
from parallax.evidence import Evidence
from parallax.jobs import verified
from parallax.erasure import Frontier,simulate
from parallax.controls import Mapper
from parallax.trial import trial
from parallax.runner import compare
from parallax.learning import decode_artifact

from tools import recheck,release,provenance
import numpy as np


class Verification(unittest.TestCase):
    def test_independent_sensor_and_movement(self):
        # The alternate engine never calls GridWorld.obs, GridWorld.step or Timeline.
        groups=records("smoke")
        for g in groups:
            cases=tuple(conditions(g))
            self.assertEqual(recheck.cases(g),cases)
            for base in (load_target(g),target(72133+g["id"],"maze")):
                for k in cases:
                    for clean in (False,True):
                        alt=recheck.Inputs(g,base,k)
                        sim=Timeline(g,k,base)
                        w=sim.reset()
                        pos,remaining=alt.origin,alt.locations
                        command=prev=previous=None
                        pickup=0
                        for tick in range(60):
                            observed,previous=sim.view(w,previous,clean=clean)
                            frame,prev=alt.frame(pos,remaining,tick,command,pickup,prev,clean)
                            self.assertEqual(frame,observed)
                            command=(g["id"]+tick//3)%4
                            u,v=recheck.DIRECTIONS[recheck.PICO[command]]
                            after=pos[0]+u,pos[1]+v
                            if not alt.blocked(after,tick):
                                pos=after
                            pickup=int(pos in remaining)
                            if pickup:
                                remaining=remaining-{pos}
                            w.step(command)
                            self.assertEqual((w.pos,w.res,int(w.got)),(pos,remaining,pickup))
                            if w.done:
                                break

    def test_independent_donor(self):
        for g,x in zip(records("smoke"),verified(RUNS/"smoke/sender"),strict=True):
            self.assertEqual(x,recheck.courier(g,x))
            changed=dict(x,path="X"+x["path"][1:])
            self.assertRaisesRegex(ValueError,"source command",recheck.courier,g,changed)

    def test_full_control_fields(self):
        g=next(x for x in records("smoke") if x["stress"])
        d=read(RUNS/"smoke/donors.json")[g["id"]]
        w=load_target(g)
        cfg=read(ROOT/"configs/confirm.json")
        names=cfg["methods"]
        models={m:decode_artifact((ROOT/"models"/(m+".px")).read_bytes()) for m in cfg["models"]}
        for r in ("persistent","mid_swap","scene"):
            ref={m:trial(Timeline(g,r,w),d,m,models=models) for m in names}
            for m,row in ref.items():
                compare(row,ref["mapper"],ref.get({"I2":"I1","D2":"D1"}.get(m)))
            self.assertEqual(recheck.cell(g,w,d,r,names,models,ref),ref)
            ref["benefit"]["path"]="X"+ref["benefit"]["path"][1:]
            with self.assertRaisesRegex(ValueError,"command"):
                recheck.receiver(recheck.Inputs(g,w,r),d,"benefit",models,ref["benefit"])

    def test_erased_frontier(self):
        x=np.zeros(55,dtype=np.float32)
        x[:25]=.5
        x[12]=0
        x[25+3]=1
        ev=Evidence()
        ev.update(None,None)
        a=Frontier()
        a.act(x,ev,None,0)
        self.assertEqual(list(a.cells.values()).count(0),23)
        self.assertEqual(a.cells[0,0],2)
        self.assertEqual(a.cells[-2,1],3)
        g=next(g for g in records("smoke") if g["stress"])
        donor=read(RUNS/"smoke/donors.json")[g["id"]]
        for m in ("mapper","benefit"):
            tl=Timeline(g,"persistent")
            self.assertEqual(simulate(tl,donor,m,True)["path"],simulate(tl,donor,m,False)["path"])
            tl=Timeline(g,"missing")
            self.assertGreater(simulate(tl,donor,m,True)["incomplete"],0)

    def test_release_members_and_extraction(self):
        for name in ("../outside","v1/../../other","/absolute","v1/folder\\escape",
                     "c:/windows","v1/CON.txt","v1/example:alternate","PARALLAX//empty","v1/last."):
            self.assertRaises(ValueError,release.safe,name)
        with tempfile.TemporaryDirectory() as holder:
            temp=Path(holder)
            path=temp/"demo.zip"
            items={"v1/requirements.txt":ROOT/"requirements.txt"}
            sha=release.write_archive(items,path)
            result=release.validate(path,temp/"tree",sha)
            self.assertEqual(result["indexed_files"],1)
            self.assertEqual(filehash(temp/"tree/v1/requirements.txt"),filehash(ROOT/"requirements.txt"))
            self.assertRaises(ValueError,release.validate,path,temp/"tree",sha)
            self.assertRaises(ValueError,release.validate,path,None,"0"*64)

    def test_all_vendored_objects(self):
        data=provenance.inventory()
        self.assertEqual(data["fixture"]["git_blobs"],10)
        self.assertEqual(sum(len(v["files"]) for v in data["vendors"].values()),55)
        self.assertEqual(data["freeze"]["comparator"],"mapper")
