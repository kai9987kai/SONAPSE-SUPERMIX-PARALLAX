"""Non-regression and API tests for the supplementary analyses, on synthetic inputs only."""
import inspect
import sys
import unittest
from pathlib import Path

import numpy as np

from parallax.adapters import core, pack, bits, APEX_TO_PICO
from parallax.controls import local_view
from parallax.evidence import CENTER
from parallax.exchange import components, fit_0123
from parallax.exchange_policy import process, paid_choice, frozen, feature_rows
from parallax.io import ROOT, RUNS, REPORTS, read, filehash
from parallax.learning import decode_artifact
from parallax.lineage import exits,fork_costs,storage
from parallax.messages import PLAN, PLAN_SHA, simulate
from parallax.packet import ABSENT,encode,decode
from parallax.paired import controller
from parallax.partition import records
from parallax.reverse_policy import ApexReceiver,PicoSender
from parallax.trial import trial
from parallax.worlds import Timeline,conditions


class Supplementary(unittest.TestCase):
    def test_resource_pair(self):
        a,b=exits()["examples"]
        self.assertEqual((a["local_gru"],a["donor"],a["cmd"]),(2,0,0))
        self.assertEqual((b["local_gru"],b["donor"],b["cmd"]),(0,0,0))
        self.assertTrue(a["probe"])
        self.assertFalse(b["probe"])
        self.assertEqual((a["remaining"],b["remaining"]),(1,2))

    def test_external_storage(self):
        a=storage()
        self.assertEqual({k:v["reported_bytes"] for k,v in a.items()},
            dict(c548=548,column=33,visual=8224,sentinel=22328,particle=18144))
        self.assertEqual([k for k,v in a.items() if v["executed_motion"]],["column"])

    def test_training_counts(self):
        stats=fork_costs()["counts"]
        self.assertEqual(stats["all"]["sampled"],read(REPORTS/"headroom.json")["sampled"])
        self.assertGreater(stats["all"]["only_probe_could_win"],0)
        self.assertGreater(stats["all"]["check_lost_vs_task"],0)

    def test_actual_candidate_prefix_and_reset(self):
        groups=records("smoke")
        donors=read(RUNS/"smoke/donors.json")
        for g,d in zip(groups,donors,strict=True):
            tl=Timeline(g,conditions(g)[0])
            row,legal,_=trial(tl,d,"benefit",trace=True)
            p=controller("benefit","mapper")
            p.reset(bytes.fromhex(d["packet"]))
            branch=core()
            for f in legal:
                x=bytes.fromhex(f["obs"])
                a=p.step(x)
                lv=local_view("mapper",p.evidence,np.frombuffer(x,"<f4"),p.log["raw"],p.log["resources"])
                branch.step(lv)
                self.assertEqual(a,f["cmd"])
                np.testing.assert_array_equal(p.first.h,branch.h)
                self.assertFalse(np.shares_memory(p.first.h,p.second.h))
                self.assertFalse({"group","truth","fault","event","future","id","seed","win"} & set(p.log))
            self.assertEqual(p.calls,row["calls"])
            p.reset(ABSENT)
            self.assertFalse(p.used or p.revoked or p.probes or p.shadow.cells)
            self.assertEqual(p.calls,0)
            self.assertFalse(p.first.h.any() or p.second.h.any())
            for msg in (b"",b"abc",b"\xff"*4):
                bad=trial(tl,d,"benefit",packet=msg)
                self.assertEqual(bad["parse"],"invalid")
                self.assertEqual(bad["path"],trial(tl,d,"mapper")["path"])

    def test_message_assignment(self):
        self.assertEqual(filehash(PLAN),PLAN_SHA)
        g=next(x for x in records("smoke") if x["family"]=="ordinary")
        d=read(RUNS/"smoke/donors.json")[g["id"]]
        cases={(x["r"],x["m"]):x for x in simulate((g,d))}
        for r in conditions(g):
            for name in ("axis","benefit"):
                get=lambda k:cases[r,name+"/"+k]
                self.assertEqual(get("short_mask")["path"],get("transcript")["path"])
                self.assertEqual((get("short_mask")["bytes"],get("transcript")["bytes"]),(4,11))
                self.assertEqual(get("constant")["packet"],encode(0).hex())
                self.assertEqual(get("empty")["packet"],ABSENT.hex())
                self.assertNotIn(decode(bytes.fromhex(get("wrong5")["packet"])),(g["mask"],g["other"]))

    def test_pico_command_without_motion_or_extra_view(self):
        p=PicoSender()
        self.assertEqual(list(inspect.signature(p.step).parameters),["serialized"])
        x=np.zeros(55,dtype="<f4")
        x[:25]=bits(1<<13)
        self.assertEqual(p.step(x.tobytes()),3)
        x[53]=1
        self.assertEqual(p.step(x.tobytes()),1)
        x[53]=0
        x[51]=1
        p.step(x.tobytes())
        self.assertTrue(p.ev.ambiguous)
        self.assertEqual(p.ev.axes,0)
        self.assertEqual(p.finish(),ABSENT)
        self.assertRaises(ValueError,p.finish)
        self.assertRaises(ValueError,p.step,x.tobytes())

    def test_apex_factual_odometry_and_null(self):
        x=bytes(25)
        b=bytes(16)
        z=bytes(4)
        p=ApexReceiver("benefit",ABSENT)
        self.assertEqual(list(inspect.signature(p.step).parameters),["walls","beacon","motion"])
        q=ApexReceiver("local",ABSENT)
        other=ApexReceiver("benefit",encode(CENTER))
        for _ in range(2):
            a=p.step(x,b,z)
            self.assertEqual(q.step(x,b,z),a)
            self.assertEqual(other.step(x,b,z),a)
        self.assertEqual(other.reject,0)
        a=p.previous
        motion=bytes(int(i==a) for i in range(4))
        p.step(x,b,motion)
        self.assertTrue(p.ev.moved)
        self.assertEqual(p.ev.axes,1<<(APEX_TO_PICO[a]>>1))
        self.assertRaises(ValueError,p.step,x,b,b"\1\1\0\0")

    def test_exchange_gate_uses_only_prefix(self):
        ex,fixed,*_=components()
        rng=np.random.default_rng(13)
        a=rng.multinomial(508,[.25]*4,size=(16,4))+1
        b=rng.multinomial(508,[.25]*4,size=(16,4))+1
        a[:,2:]=1
        left=process(a,b,8,ex,fixed)
        b[4:]=b[4:,::-1]
        right=process(a,b,8,ex,fixed)
        for key in left:
            np.testing.assert_array_equal(left[key][:4],right[key][:4])
        self.assertEqual(left["before"][8],ex.RESET)
        model=decode_artifact((ROOT/"models/linear.px").read_bytes())
        choices=frozen(model,left["features"],left["disagree"])
        self.assertTrue((choices[~left["disagree"]]==0).all())
        self.assertTrue(np.array_equal(left["benefit"]>=2,left["disagree"]))
        self.assertRaises(ValueError,fit_0123,[],[],128,20)

    def test_paid_speech_has_a_real_effect(self):
        ex,*_=components()
        frame=np.array([1,1],dtype="u1")
        missing=np.array([[False,False,True,True]]*2)
        twin=ex.flip(frame,missing)
        self.assertFalse(np.array_equal(frame,twin))
        np.testing.assert_array_equal(frame,ex.flip(twin,missing))
        counts=np.array([[2,506,2,2],[506,2,2,2]])
        choice=paid_choice(frame,twin,frame,np.array([2,2]),counts,ex.WORDS)
        self.assertEqual(list(choice),[twin[0],frame[1]])
        self.assertRaises(ValueError,paid_choice,frame,twin,frame,np.array([2,2]),counts[:1],ex.WORDS)
