"""Negative tests for the separate publication checks. No experiments are rerun here."""
import copy
from decimal import Decimal
import unittest

from tools.check_tables import numbers,compare
from tools.verify_replays import replay_record,verify_record,add_native
from collections import Counter


class ReplayCommitmentTests(unittest.TestCase):
    def setUp(self):
        self.groups=[dict(id=9,family="healthy")]
        self.senders=[dict(g=9,win=0,steps=4,packet="00000002")]
        self.methods=["mapper","benefit"]
        self.rows=[dict(g=9,D=0,r="healthy",m=m,path="EW",steps=2,calls=i*2,win=0)
                   for i,m in enumerate(self.methods)]
        self.record=dict(index=0,key="run",**self.join(self.rows))

    def join(self,rows):
        return replay_record(self.groups,self.senders,rows,self.methods)

    def test_commitment_catches_different_commands_despite_equal_totals(self):
        changed=copy.deepcopy(self.rows)
        changed[0]["path"]="WE"
        other=self.join(changed)
        self.assertEqual(other["counts"],self.record["counts"])
        with self.assertRaisesRegex(ValueError,"matched mismatch"):
            verify_record(self.record,other,"run",0)
        verify_record(self.record,self.join(self.rows[::-1]),"run",0)

    def test_missing_and_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            self.join(self.rows+self.rows[:1])
        with self.assertRaisesRegex(ValueError,"missing"):
            self.join(self.rows[:1])
        with self.assertRaisesRegex(ValueError,"donor"):
            self.join([dict(self.rows[0],D=1),self.rows[1]])

    def test_identity_and_totals(self):
        expected=self.join(self.rows)
        for key,index in (("changed",0),("run",1)):
            with self.assertRaisesRegex(ValueError,"identity"):
                verify_record(self.record,expected,key,index)
        expected["counts"]["calls"]+=1
        with self.assertRaisesRegex(ValueError,"counts mismatch"):
            verify_record(self.record,expected,"run",0)

    def test_malformed_shadow_cost_only_for_first_condition(self):
        c=Counter()
        add_native(c,dict(g=1,m="mapper",steps=35,r="persistent",calls=0,win=1),"persistent")
        add_native(c,dict(g=1,m="mapper",steps=43,r="random",calls=0,win=0),"persistent")
        self.assertEqual(c["calls"],105)
        self.assertEqual(c["wins"],4)
        self.assertEqual(c["ticks"],183)
        self.assertEqual(c["malformed_fallback"],3)
        self.assertEqual(c["snapshots"],5)


class TranscriptionTests(unittest.TestCase):
    def test_signed_units_and_counts(self):
        self.assertEqual(numbers("−0.2024 pp · 17,220¹ · [table](../123/x.json)"),
                         [Decimal("-0.2024"),Decimal(17220)])
        self.assertEqual(compare("−0.2024",(-.20243326822916666,),"joint"),1)
        self.assertEqual(compare("85.1563%",(85.15625,),"validation"),1)
        for bad in ("0.2024","−0.2025","−0.2","−0.2024 · 123"):
            with self.assertRaises(ValueError):
                compare(bad,(-.20243326822916666,),"joint")
