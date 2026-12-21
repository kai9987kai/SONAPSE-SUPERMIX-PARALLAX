"""Exercise the second implementation on panels that do not use commissioned outcomes."""
import gzip
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from parallax.io import ROOT, canonical, read
from parallax.statistics import decision, Panel
from tools import independent_score as other


def simulated_panel(mode):
    rng=random.Random(619)
    groups,records,data,donors=[],[],{},[]
    for family,count,repeats in [("ordinary",160,1),("healthy",104,1),
                                 ("row",31,4),("column",63,4)]:
        for k in range(count):
            same=rng.randrange(4)
            for j in range(repeats):
                i=len(groups)
                g=dict(id=i,cluster=f"{family}/{k}",family=family,
                    topology="maze" if (k+j)%4==0 else "rect",stress=k%4==0)
                groups.append(g)
                d=rng.randint(0,1)
                donors.append(dict(win=d))
                for reg in other.strata(g):
                    if mode=="tied":
                        triplet=(1,1,1)
                    elif mode=="gain":
                        triplet=(1,0,0)
                    elif mode=="loss":
                        triplet=(0,1,1)
                    elif mode=="sparse":
                        triplet=(int(k%23!=1),int(k%31!=0),1)
                    else:
                        triplet=[rng.randint(0,1),rng.randint(0,1),rng.randint(0,1)]
                        if same==0:
                            triplet[0]=0
                    data[i,reg]=dict(zip(("C","L","B"),triplet))
                    for m,value in data[i,reg].items():
                        records.append(dict(g=i,r=reg,m=m,win=value,D=d,steps=1,probes=0,
                          calls=1,hits=0,overrides=0,bytes=0,reject=-1,used=0,agree=0,
                          agree_blocked=0,blocked_probes=0))
    return Panel(groups,records),groups,data,donors


class SecondImplementation(unittest.TestCase):
    def test_linked_histograms_and_guards(self):
        spec=dict(read(ROOT/"configs/confirm.json"),C="C",B="B",L="L")
        for mode in ("tied","gain","loss","sparse","mixed"):
            with self.subTest(mode=mode):
                panel,groups,data,donors=simulated_panel(mode)
                draws=50000 if mode=="mixed" else 2391
                result,n=other.evaluate(groups,data,spec,299,draws)
                self.assertEqual(n,dict(ordinary=160,healthy=104,structured=94))
                expected=decision(panel,"C","L","B",draws,299)
                for name,out in result.items():
                    for key,v in out.items():
                        self.assertAlmostEqual(v,expected["tests"][name][key],places=10)
                for r in other.outcome_table(data,donors,spec,("C","L","B")):
                    p=panel.paired(r["method"],"L",r["regime"])
                    self.assertEqual(r["wins"],p["left"])
                    self.assertEqual(r["vs_L_wins"],p["wins"])
                    self.assertEqual(r["vs_L_ties"],p["ties"])
                    self.assertEqual(r["vs_L_losses"],p["losses"])
                    self.assertEqual(r["joint_pct"],p["joint_left_pct"])

    def test_symmetric_interval(self):
        for n in (1,128,768,4096):
            for x in (0.,1/n,.25,.33333,.5,1.):
                lo,hi=other.risk_interval(x,n,1/240)
                a,b=other.risk_interval(1-x,n,1/240)
                self.assertAlmostEqual(1-hi,a,places=12)
                self.assertAlmostEqual(1-lo,b,places=12)
                if x==0.:
                    self.assertAlmostEqual(hi,1-(1/240)**(1/n),places=12)

    def test_invalid_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            config={"shards":1}
            (folder/"config.json").write_bytes(canonical(config))
            path=folder/"00000.jsonl.gz"
            contents=gzip.compress(b'{"g":1}\n')
            path.write_bytes(contents)
            key=other.object_sha(config)
            m={"key":key,"index":0,"count":1,"sha256":other.sha(path)}
            marker=folder/"00000.ok"
            marker.write_bytes(canonical(m))
            seal={"exceptions":[],"shards":[other.sha(marker)],"key":key,"count":1}
            (folder/"complete.json").write_bytes(canonical(seal))
            self.assertEqual(list(other.read_stage(folder)),[{"g":1}])
            path.write_bytes(contents[:-1]+b"x")
            with self.assertRaisesRegex(ValueError,"damaged shard"):
                list(other.read_stage(folder))
            path.write_bytes(contents)
            marker.write_bytes(canonical(dict(m,count=2)))
            with self.assertRaisesRegex(ValueError,"changed completion"):
                list(other.read_stage(folder))
            marker.unlink()
            with self.assertRaisesRegex(ValueError,"missing shard"):
                list(other.read_stage(folder))
