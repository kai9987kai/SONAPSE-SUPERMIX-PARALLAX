import copy
import unittest
from collections import Counter
import numpy as np
from parallax.statistics import (summary, bootstrap, Panel, decision, cluster_parts,
                                  kl_limit, ALPHA, factorial, projections)
from parallax.audit import check_cell,physics
from parallax.worlds import conditions, load_target, Timeline
from parallax.partition import cohort
from parallax.io import RUNS, read, ROOT
from parallax.runner import deploy
from parallax.trial import trial
from parallax.training import allowed, fork
from parallax.learning import fit,export_artifact,decode_artifact
from parallax.selector import FEATURES


def toy(kind):
    groups=[]
    for i,name in enumerate(("ordinary","healthy","column","column")):
        groups.append(dict(id=i,family=name,cluster=str(min(i,2)),topology="rect",stress=False))
    rows=[]
    for g in groups:
        for r in conditions(g):
            for m in ("C","L"):
                win=(kind=="perfect" and m=="C") or (kind=="harm" and m=="L")
                rows.append(dict(g=g["id"],r=r,m=m,win=int(win),D=1,steps=60,probes=0,calls=60,
                    hits=0,overrides=0,bytes=0,reject=-1,used=0,agree=0,agree_blocked=0,blocked_probes=0))
    return Panel(groups,rows)


class Inference(unittest.TestCase):
    def test_analytic(self):
        s=summary([1,1,0,0],[0,1,0,1])
        self.assertEqual([s[k] for k in ("wins","losses","ties","delta_pp")],[1,1,2,0])
        for mode,scale in (("ties",0),("perfect",1),("harm",-1)):
            p=toy(mode)
            out=decision(p,"C","L","L",draws=1000)
            self.assertEqual(out["tests"]["joint"]["delta_pp"],scale*50.)
            self.assertEqual(out["tests"]["transfer"]["delta_pp"],scale*100.)
            self.assertEqual(out["tests"]["structured"]["support"][0]["clusters"],1)
            self.assertFalse(out["statistical_pass"])
            self.assertEqual(projections(p,"C","L","L")[0]["C"],50*(1+int(mode=="perfect")))
        self.assertAlmostEqual(7.8125/4/2,.9765625)
        self.assertGreater(kl_limit(0,2048,ALPHA,True),0)
        self.assertAlmostEqual(kl_limit(0,2048,ALPHA,True),1-ALPHA**(1/2048))

    def test_matched_draws(self):
        a=np.zeros((12,6))
        a[::2,0]=1
        a[:,3]=-a[:,0]
        est,rep=bootstrap([("ordinary","rect",1,a)],2500,123)
        self.assertEqual(est[0],.5)
        self.assertTrue(np.all(rep[:,0]==-rep[:,3]))

    def test_damage(self):
        g=cohort("smoke")[2]
        d=deploy(g)
        tl=Timeline(g,"scene")
        a,b=[trial(tl,d,name) for name in ("mapper","I1")]
        check_cell([a,b],["mapper","I1"])
        self.assertRaises(ValueError,check_cell,[a,a],["mapper","I1"])
        self.assertRaises(ValueError,check_cell,[a],["mapper","I1"])
        wrong=copy.deepcopy(a)
        wrong["hits"]+=1
        self.assertRaises(ValueError,physics,load_target(g),g,wrong)
        with self.assertRaises(ValueError):
            allowed(dict(g,split="validation"))
        with self.assertRaises(ValueError):
            allowed(dict(g,split="train",cluster="confirm/ordinary/900"))
        self.assertRaises(ValueError,fit,[dict(cluster="confirm/0")],range(5))

    def test_cold_start(self):
        from parallax.paired import controller
        from parallax.packet import encode, ABSENT
        from parallax.controls import FACTORIAL,RULES
        g=cohort("smoke")[2]
        d=deploy(g)
        for m in (*FACTORIAL,*RULES,"map_hint","map_check"):
            p=controller(m,"mapper")
            tl=Timeline(g,"persistent")
            msg=bytes.fromhex(d["packet"])
            p.reset(msg)
            p.step(tl.view(tl.reset())[0])
            p.reset(ABSENT)
            self.assertEqual(p.calls,0)
            self.assertEqual(p.t,0)
            self.assertEqual(p.evidence.known,0)
            self.assertFalse(p.revoked)
            l=trial(tl,d,"mapper")
            for packet in (ABSENT,b"short",encode(g["mask"]^4096)):
                x=trial(tl,d,m,packet=packet)
                self.assertEqual((x["path"],x["steps"],x["win"]),(l["path"],l["steps"],l["win"]))

    def test_intervention(self):
        from parallax.selector import choose,options
        from parallax.evidence import Evidence
        ev=Evidence()
        ev.update(0,None)
        local=np.zeros(55,np.float32)
        donor=local.copy()
        donor[13]=1
        candidates=options(3,1,local,donor,ev,1<<13)
        self.assertTrue(choose("benefit",candidates,3,1,ev,2,0)[1])
        self.assertFalse(choose("benefit",candidates,3,3,ev,2,0)[1])
        self.assertFalse(choose("benefit",candidates,3,1,ev,2,8)[1])
        self.assertFalse(choose("benefit",candidates,3,1,ev,0,0)[1])
        row=(31<<5)|(31<<15)
        self.assertEqual(options(3,1,local,donor,ev,row)[3]["distinct"],0)

    def test_integer_models(self):
        for path in (ROOT/"models").glob("*.px"):
            b=path.read_bytes()
            self.assertLessEqual(len(b),1024)
            self.assertEqual(export_artifact(decode_artifact(b)),b)
            self.assertRaises(ValueError,decode_artifact,b[:-1])
