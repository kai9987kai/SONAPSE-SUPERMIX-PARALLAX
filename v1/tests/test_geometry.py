import itertools
import random
import unittest

from parallax.packet import (ABSENT, FULL, encode, decode, parse, transcript, unpack_transcript)
from parallax.reference import solve, twins
from parallax.evidence import Evidence, MOVES, signature, difference, propagate, EDGE, CENTER


def make_views(side,mask,commands,seed):
    rng=random.Random(seed)
    grid=[[rng.randrange(2) for _ in range(11)] for _ in range(11)]
    pos=[(5,5)]
    for a in commands:
        dr,dc=MOVES[a]
        r,c=pos[-1]
        pos.append((r+dr,c+dc))
    for r,c in pos:
        grid[r][c]=0
    k=side//2
    return [[grid[r+i//side-k][c+i%side-k]^((mask>>i)&1) for i in range(side**2)]
            for r,c in pos]


def word(bits):
    return sum(v<<i for i,v in enumerate(bits))


class Geometry(unittest.TestCase):
    def test_three(self):
        for mask in range(512):
            cmds=(mask%2,2+(mask//2)%2)
            frames=make_views(3,mask,cmds,100+mask)
            self.assertEqual(word(solve(frames,[MOVES[c] for c in cmds],3)),mask)

    def test_bounded(self):
        rng=random.Random(8812)
        for i in range(512):
            mask=rng.randrange(1<<25)
            cmds=(i%4, (i%4)^2^((i//4)%2))
            frames=make_views(5,mask,cmds,i)
            ref=solve(frames,[MOVES[c] for c in cmds])
            self.assertEqual(word(ref),mask)
            ev=Evidence()
            for j,(view,cmd) in enumerate(zip(frames,(None,*cmds),strict=True)):
                ev.update(word(view),cmd,executed=True)
                partial=solve(frames[:j+1],[MOVES[c] for c in cmds[:j]])
                self.assertEqual(ev.known,word([int(x is not None) for x in partial]))
                self.assertEqual(ev.bits,word([x or 0 for x in partial]))
            self.assertEqual(ev.mask,mask)
            self.assertEqual(ev.counts,[1,1])
            self.assertEqual(sum(v.bit_count() for v in ev.seen),40)

    def test_twin_transcripts(self):
        a,b=twins()
        self.assertEqual(a["frames"],b["frames"])
        self.assertEqual(len(a["frames"][0]),55)
        self.assertNotEqual(a["mask"],b["mask"])
        self.assertEqual(len(set(a["positions"])),3)
        self.assertEqual(len(set(b["positions"])),1)
        ev=Evidence()
        for obs,cmd in zip(a["frames"],(None,3,0),strict=True):
            ev.update(word(obs[:25]),cmd)
        self.assertTrue(ev.ambiguous)
        self.assertEqual(ev.known,CENTER)
        self.assertEqual(ev.axes,0)

    def test_row_column(self):
        for axis in (0,1):
            for p,q in itertools.combinations((0,1,3,4),2):
                cells=[5*i+j if axis==1 else 5*j+i for i in (p,q) for j in range(5)]
                for five in itertools.combinations(cells,5):
                    m=sum(1<<i for i in five)
                    n=m^sum(1<<i for i in cells)
                    self.assertEqual(m.bit_count(),n.bit_count())
                    self.assertEqual(signature(m,axis),signature(n,axis))
                    self.assertNotEqual(signature(m,1-axis),signature(n,1-axis))

    def test_change_missing_and_age(self):
        frames=list(map(word,make_views(5,1<<12,(3,1,3),371)))
        ev=Evidence()
        for obs,c in zip(frames[:3],(None,3,1),strict=True):
            ev.update(obs,c,executed=True)
        self.assertEqual(ev.mask,1<<12)
        ev.update(frames[-1]^1,3,1<<12)
        self.assertTrue(ev.conflicts)
        self.assertTrue(ev.mismatch)
        self.assertIsNone(ev.mask)
        ev.update(None,3)
        self.assertEqual(ev.known,0)
        self.assertIsNone(ev.prev)
        ev.update(frames[0],3)
        ev.update(frames[1],3)
        self.assertEqual(ev.axes,2)
        for _ in range(17):
            ev.update(frames[1],2)
        self.assertEqual(ev.known,CENTER)
        ev.update(frames[1]^CENTER,1,1<<12)
        self.assertTrue(ev.mismatch)

    def test_resource_check(self):
        ev=Evidence()
        ev.update(1,None,0,1)
        self.assertTrue(ev.resource_bad)
        self.assertTrue(ev.mismatch)

    def test_parser(self):
        self.assertEqual(encode(None),ABSENT)
        self.assertEqual(encode(0),b"\0\0\0\2")
        for mask in (None,0,1,1<<12,FULL):
            self.assertEqual(decode(encode(mask)),mask)
        for p in (b"",b"abcd!",b"abc",b"\1\0\0\0",None,1,*(int(1<<k).to_bytes(4,"little") for k in range(26,32))):
            self.assertRaises(ValueError,decode,p)
            self.assertEqual(parse(p),(None,"invalid"))
        for mask in (True,-1,FULL+1,0.0):
            self.assertRaises(ValueError,encode,mask)
        for m in itertools.product((0,1),repeat=2):
            fields=([FULL,0,1],[3,1],list(m))
            payload=transcript(*fields)
            self.assertEqual(len(payload),11)
            self.assertEqual(unpack_transcript(payload),fields)
            self.assertRaises(ValueError,unpack_transcript,payload[:-1]+b"\xff")
