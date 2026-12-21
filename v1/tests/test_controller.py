import copy
import inspect
import sys
import unittest

import numpy as np

from parallax.adapters import core, bits, APEX_TO_PICO, PICO_TO_APEX, Sender, decode_transcript
from parallax.controls import (LOCAL, PAIRS, FACTORIAL, RULES, TIMING, LARGE, filter_for, optional_source,
                               local_view, safe_mask)
from parallax.evidence import Evidence, MOVES, CENTER
from parallax.memory import Receiver
from parallax.packet import ABSENT, encode, decode
from parallax.partition import cohort
from parallax.runner import deploy, episode, Guard, compare, assign
from parallax.selector import options, choose
from parallax.worlds import generate, target, Timeline
from apex.world import MOVES as AP
from ascent.env import ACTIONS


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups=cohort("smoke")
        cls.ds=[deploy(g) for g in cls.groups]
        assign(cls.groups,cls.ds,9)

    def test_sender_directions_and_baseline(self):
        import pilot
        self.assertEqual(len(set(PAIRS.values())),8)
        for a in range(4):
            self.assertEqual(AP[a],MOVES[APEX_TO_PICO[a]])
            self.assertEqual(PICO_TO_APEX[APEX_TO_PICO[a]],a)
            self.assertEqual(tuple(ACTIONS[a]),MOVES[a])
        sender=Sender()
        self.assertEqual(sender.finish(),ABSENT)
        self.assertRaises(RuntimeError,sender.finish)
        self.assertRaises(RuntimeError,sender.observe,bytes(25),bytes(4))
        policy=pilot.Agent(pilot.ROOT/"apex/w4.apex",pilot.APEX_HASH)
        for g,d in zip(self.groups,self.ds,strict=True):
            ref=pilot.donor(policy,generate(g["source"]),bits(g["mask"]),"fixed")
            for ours,theirs in (("packet","sent"),("found","found_at"),("win","win"),
                                ("hits","hits"),("steps","steps"),("overrides","overrides")):
                self.assertEqual(d[ours],ref[theirs])
            self.assertEqual(decode_transcript(bytes.fromhex(d["bars"])).hex(),d["short"])
            self.assertEqual(d["probes"],2)

    def test_fallback(self):
        g=self.groups[2]
        d=self.ds[2]
        tl=Timeline(g,"persistent")
        for base in ("ES","bounded","passive","mapper","local2","random_pair"):
            l=episode(tl,d,base)
            for i,name in enumerate((*FACTORIAL,*RULES,"compatible","reset","replay4","preactive")):
                packet=(ABSENT,b"x",encode(g["mask"]^CENTER))[i%3]
                result=episode(tl,d,name,base,packet=packet)
                self.assertEqual((result["path"],result["steps"],result["win"],result["probes"]),
                                 (l["path"],l["steps"],l["win"],l["probes"]))
                if packet==b"x":
                    self.assertEqual(result["parse"],"invalid")
        for name in (*FACTORIAL,*RULES,*TIMING):
            compare(episode(tl,d,name,packet=ABSENT),episode(tl,d,"ES"))

    def test_prefix_fact_and_state(self):
        g=self.groups[2]
        d=self.ds[2]
        msg=bytes.fromhex(d["packet"])
        self.assertIsNotNone(decode(msg))
        for name in ("I2","D2","axis"):
            p=Receiver(name)
            p.reset(msg)
            self.assertIs(p.first.T["w_ih"],p.second.T["w_ih"])
            self.assertFalse(p.first.T["w_ih"].flags.writeable)
            self.assertFalse(np.shares_memory(p.first.h,p.second.h))
            fresh=core()
            frames=[]
            tl=Timeline(g,"persistent")
            w=tl.reset()
            while not w.done:
                obs,_=tl.view(w)
                frames.append(obs)
                a=p.step(obs)
                lv=local_view("ES",p.evidence,np.frombuffer(obs,"<f4"),p.log["raw"],p.log["resources"])
                fresh.step(lv)
                np.testing.assert_array_equal(p.first.h,fresh.h)
                self.assertFalse(np.shares_memory(p.first.h,p.second.h))
                w.step(a)
            h=p.first.h.copy()
            n=p.calls
            p.reset(msg)
            self.assertEqual(p.calls,0)
            for obs in frames:
                p.step(obs)
            np.testing.assert_array_equal(h,p.first.h)
            self.assertEqual(p.calls,n)
            self.assertEqual(list(inspect.signature(p.reset).parameters),["packet"])
            self.assertEqual(list(inspect.signature(p.step).parameters),["obs55"])

    def test_noninterference(self):
        g=self.groups[2]
        d=self.ds[2]
        tl=Timeline(g,"persistent")
        for name in (*FACTORIAL,"axis","benefit"):
            p=Receiver(name)
            p.reset(bytes.fromhex(d["packet"]))
            w=tl.reset()
            prefix=[]
            for _ in range(5):
                obs,_=tl.view(w)
                cmd=p.step(obs)
                prefix.append((obs,cmd,copy.deepcopy(p.log)))
                w.step(cmd)
            # Replace every unavailable datum, retain just legal input and packet.
            fake=dict(g,split="other",mask=0,other=1,id=999,source=0,target=0)
            d2=dict(d,win=1-d["win"],steps=1,found=91,shuffled_id=fake["id"])
            state=Receiver(name)
            state.reset(bytes.fromhex(d2["packet"]))
            future=[bytes(220)]*3
            for obs,cmd,log in prefix:
                self.assertEqual(state.step(obs),cmd)
                self.assertEqual(state.log,log)
            future.reverse()
            np.testing.assert_array_equal(state.first.h,p.first.h)
            self.assertTrue(set(vars(state)).isdisjoint({"world","seed","mask","source","split","group"}))

    def test_instant_conflict(self):
        p=Receiver("D2")
        p.reset(encode(0))
        x=np.zeros(55,np.float32)
        a=p.step(x)
        x[50+a]=1.
        x[2]=1.
        p.step(x)
        self.assertTrue(p.log["reject"])
        self.assertFalse(p.log["active"])
        self.assertFalse(p.used)

    def test_timing(self):
        for g,d in zip(self.groups,self.ds,strict=True):
            regime="random" if g["family"]=="ordinary" else "healthy" if not g["mask"] else "structured"
            tl=Timeline(g,regime)
            for pair in (("I1","I2"),("D1","D2")):
                one,t1,_=episode(tl,d,pair[0],trace=True)
                two,t2,_=episode(tl,d,pair[1],trace=True)
                self.assertEqual(one["reject"],two["reject"])
                stop=one["reject"] if one["reject"]>=0 else 60
                self.assertEqual(one["path"][:stop],two["path"][:stop])
                if pair[0]=="D1" and two["first"]>=0:
                    k=two["first"]
                    self.assertTrue(t2[k]["checked"])
                    self.assertEqual(t1[k]["scores"],t2[k]["advice_scores"])
                self.assertEqual(one["steps"],one["calls"])
                self.assertLessEqual(two["calls"],two["steps"]*2)

    def test_budgets(self):
        guard=Guard()
        info=dict(cmd=2,base=2,probe=True)
        guard.step(0,2,info,2)
        guard.step(1,2,info,2)
        self.assertEqual(guard.overrides,0)
        self.assertRaises(ValueError,guard.step,2,2,info,1)
        self.assertRaises(ValueError,Guard().step,59,2,info,1)
        self.assertRaises(ValueError,Guard().step,1,2,info,3)
        self.assertRaises(ValueError,Guard().step,1,2,dict(info,probe=False,local=1,donor=2,active=False),1)
        self.assertTrue(any(episode(Timeline(g,"healthy"),d,"ES")["blocked_probes"]
                      for g,d in zip(self.groups,self.ds,strict=True)))

    def test_unreliable_and_change(self):
        tl=Timeline(self.groups[2],"missing")
        w=tl.reset()
        msg=bytes.fromhex(self.ds[2]["packet"])
        p=Receiver("axis")
        p.reset(msg)
        x,_=tl.view(w)
        self.assertIn(-1,np.frombuffer(x,"<f4"))
        p.step(x)
        self.assertTrue(p.evidence.invalid)
        self.assertIsNone(p.evidence.mask)
        self.assertFalse(p.log["active"])
        self.assertRaises(ValueError,p.step,bytes(2))

    def test_external(self):
        self.assertEqual(filter_for("c548").state_bytes,548)
        self.assertEqual(optional_source("column").ColumnCalibration(1).prev.nbytes,25)
        for name in LARGE:
            p=Receiver(name)
            p.reset()
            self.assertIn(p.step(target(9).obs()),range(4))
