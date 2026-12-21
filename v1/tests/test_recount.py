"""Known-answers and corruption tests for the descriptive checks."""
from itertools import permutations,product
import unittest

from tools import decision_paths as paths
from tools import secondary_score as check
from parallax.packet import transcript,encode
import numpy as np


class RecountTests(unittest.TestCase):
    def test_assignment_against_python_integers(self):
        # Exhaust the 6,144 terms in two independent ways, including an all-tie case.
        rng=np.random.default_rng(214)
        a=np.full((3,4,4),128,np.int64)
        b=a.copy()
        for array in (a,b):
            for panel in (0,1):
                for position in range(4):
                    array[panel,position]=1+rng.multinomial(508,[.1,.2,.4,.3])
        a[:,[0,3]]=1
        marginal,joint=check.assignment(a,b)
        self.assertEqual((marginal[-1],joint[-1]),(0,0))
        for i in (0,1):
            def terms(digits):
                for assignment in permutations(range(4)):
                    score=1
                    for t,d in enumerate(digits):
                        score*=int(a[i,t,d])*int(b[i,assignment[t],d])
                    yield score
            all_scores=[list(terms(w)) for w in product(range(4),repeat=4)]
            for winner,fn in ((marginal[i],sum),(joint[i],max)):
                self.assertEqual(winner,max(range(256),key=lambda k:fn(all_scores[k])))
        bad=b.copy()
        bad[1,2,1]+=1
        self.assertRaisesRegex(ValueError,"class counts",check.assignment,a,bad)

    def test_independent_short_packet(self):
        # Synthetic static views have free centers after both translations.
        rng=np.random.default_rng(14)
        for mask in [0,1<<12,2**25-1,*map(int,rng.integers(0,2**25,50))]:
            board=rng.integers(0,2,(6,6))
            board[2,2]=board[2,3]=board[3,3]=0
            frames=[mask^sum(int(x)<<j for j,x in enumerate(board[r:r+5,c:c+5].ravel()))
                    for r,c in ((0,0),(0,1),(1,1))]
            for motion in ((0,0),(0,1),(1,0),(1,1)):
                packet=transcript(frames,[1,2],motion)
                expected=encode(mask if all(motion) else None).hex()
                self.assertEqual(check.short_estimate(packet.hex()),expected)
        self.assertRaises(ValueError,check.short_estimate,"00"*10)
        self.assertRaises(ValueError,check.short_estimate,"ff"*11)

    def test_twin_preserves_packet(self):
        i=np.arange(128).reshape(32,4)
        m=np.vstack([np.roll([True,True,False,False],j%4) for j in range(32)])
        mirror=check.flip(i,m)
        self.assertTrue(np.array_equal(i[~m],mirror[~m]))
        self.assertTrue(np.all(i[m]!=mirror[m]))
        self.assertTrue(np.array_equal(check.flip(mirror,m),i))

    def test_paid_but_unchanged_move(self):
        r=dict(m="benefit",probe_ticks=1,steps=3,path="ESE",hits=0,win=1,probes=1,
               pickups=5,calls=4,blocked_probes=0)
        v=dict(r,m="axis",probe_ticks=0,probes=0)
        case=paths.delta(r,v)
        self.assertEqual((case["same_path_different_debits"],case["paths_changed"]),(1,0))
        case=paths.delta(r,dict(v,path="ESN",win=0))
        self.assertEqual((case["earlier_debit_difference"],case["wins"]),(1,1))
        self.assertRaisesRegex(ValueError,"physical outcomes",paths.delta,r,dict(v,win=0))
        self.assertRaisesRegex(ValueError,"stopped early",paths.delta,r,dict(v,path="ES"))
        self.assertRaisesRegex(ValueError,"budget",check.counter,dict(r,probe_ticks=8))
        self.assertRaisesRegex(ValueError,"budget",check.counter,dict(r,calls=7))

    def test_recount_rejects_corrupted_pair(self):
        ref=dict(n=4,left=2,right=2,left_pct=50.,right_pct=50.,wins=1,losses=1,ties=2,delta_pp=0.)
        check.check_pair(ref,[1,0,1,0],[1,1,0,0])
        self.assertRaisesRegex(ValueError,"wins",check.check_pair,dict(ref,wins=2),[1,0,1,0],[1,1,0,0])
        self.assertRaisesRegex(ValueError,"non-binary",check.check_pair,ref,[1,2,1,0],[1,1,0,0])
        self.assertRaisesRegex(ValueError,"unpaired",check.check_pair,ref,[1,0,1],[1,1,0,0])
