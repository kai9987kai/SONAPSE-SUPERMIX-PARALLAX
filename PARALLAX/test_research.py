"""Calibration invariants and independent checks on saved episode records."""
import csv
import json
import hashlib
import unittest
from pathlib import Path
import pilot as p
import numpy as np
import challenge

def patch(wall, pos, mask):
    r,c = pos
    return wall[r-2:r+3,c-2:c+3].ravel() ^ mask

def records(folder):
    path = p.ROOT / folder / 'episodes.csv'
    info = json.loads((path.parent/'summary.json').read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != info['csv_sha256']:
        raise AssertionError('Changed evidence file '+folder)
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f)),info

class Geometry(unittest.TestCase):
    def test_identity(self):
        p.verify()

    def test_packet(self):
        for v in (None,0,1,1<<12,p.FULL):
            self.assertEqual(len(p.packet(v)),4)
            self.assertEqual(p.decode(p.packet(v)),v)
        for msg in (b'',b'a',bytes(3),bytes(5),bytes((2,0,0,0)),bytes((0,0,0,8))):
            with self.assertRaises(ValueError):
                p.decode(msg)

    def test_translated_views(self):
        rng=np.random.default_rng(55123)
        for i in range(256):
            grid=rng.integers(0,2,(11,11),dtype=np.int8)
            mask=rng.integers(0,2,25,dtype=np.int8)
            first=p.DIR[i%4]
            second=p.DIR[(i+(-1 if i%8<4 else 1))%4]
            a=np.array([5,5])
            positions=[a,a+first,a+first+second]
            for pos in positions:
                grid[tuple(pos)]=0
            cal=p.Overlap()
            for t,(pos,move) in enumerate(zip(positions,[(0,0),first,second])):
                cal.push(patch(grid,pos,mask),move)
                if t<2:
                    self.assertIsNone(cal.mask)
            self.assertEqual(cal.mask,p.code(mask))
            self.assertFalse(cal.conflict)

    def test_one_axis_only(self):
        grid=np.zeros((11,11),dtype=np.int8)
        m=p.bits(138497)
        alt=m.copy()
        alt[5:10]^=1
        cal=p.Overlap()
        last=patch(grid,(4,4),m)
        cal.push(last,(0,0))
        for col in (5,6,7):
            now=patch(grid,(4,col),m)
            cal.push(now,(0,1))
            self.assertTrue(challenge.compatible(last,now,(0,1),p.code(alt)))
            last=now
        self.assertIsNone(cal.mask)
        self.assertFalse(challenge.compatible(last,patch(grid,(5,7),m),(1,0),p.code(alt)))

    def test_indistinguishable_motion(self):
        # World A is free. In B both requested moves are blocked. The true
        # placements and the masks differ even though observed histories agree.
        a=np.zeros((13,13),dtype=np.int8)
        b=a.copy()
        b[6,7]=1
        b[5,6]=1
        m=p.bits(1<<13)
        n=p.bits(1<<7)
        for pos in [(6,6),(6,7),(5,7)]:
            np.testing.assert_array_equal(patch(a,pos,m),patch(b,(6,6),n))

    def test_conflict(self):
        cal=p.Overlap()
        cal.push(p.bits(0),(0,0))
        cal.push(p.bits(1<<12),(0,1))
        cal.push(p.bits(0),(1,0))
        self.assertTrue(cal.conflict)
        self.assertIsNone(cal.mask)

class Audit(unittest.TestCase):
    def test_main(self):
        rows,stats=records('evidence')
        self.assertEqual(len(rows),stats['n'])
        self.assertEqual(len(set(r['mask'] for r in rows)),len(rows))
        for arm,score in stats['recipient_wins'].items():
            self.assertEqual(sum(int(r['r_'+arm+'_win']) for r in rows),score)
        for m in p.MODES:
            self.assertEqual(sum(int(r['d_'+m+'_win']) for r in rows),stats['donor'][m]['wins'])
            for r in rows:
                self.assertLessEqual(int(r['d_'+m+'_overrides']),2)
                msg=p.decode(bytes.fromhex(r['d_'+m+'_sent']))
                self.assertTrue(int(r['mask']).bit_count()==5)
                self.assertIn(msg,(None,int(r['mask'])))
                arm='r_clean_' if msg is not None else 'r_self_'
                for k in ['win','steps']:
                    self.assertEqual(r['r_'+m+'_'+k],r[arm+k])

    def test_stress(self):
        rows,stats=records('stress')
        extra,br=records('bridge')
        original,_=records('evidence')
        self.assertEqual(len(rows),stats['n'])
        self.assertEqual(br['source_sha256'],stats['csv_sha256'])
        self.assertEqual(len(extra),len(rows))
        for key in ('source_map','target_map'):
            self.assertFalse(set(r[key] for r in rows) & set(r[key] for r in original))
        for r,e in zip(rows,extra):
            self.assertEqual(r['target'],e['target'])
            a,b=int(r['mask']),int(r['changed'])
            self.assertNotEqual(a,b)
            self.assertEqual((a^b)&(1<<12),0)
            self.assertEqual(a.bit_count(),5)
            self.assertEqual(b.bit_count(),5)
            self.assertEqual(int(e['alias_mask']),a^(31<<5))
            self.assertIn(p.decode(bytes.fromhex(r['d_sent'])),(None,a))
            self.assertEqual(r['same_trust_win'],r['same_revoke_win'])
        for name in ['same','changed']:
            for arm in challenge.MODES:
                self.assertEqual(sum(int(r[name+'_'+arm+'_win']) for r in rows),stats[name]['wins'][arm])
        for name in ['same','changed','row_alias']:
            self.assertEqual(sum(int(e[name+'_win']) for e in extra),br[name]['wins'])
            self.assertEqual(sum(int(e[name+'_baseline']) for e in extra),br[name]['local_L'])

    def test_two_row_symmetry(self):
        rows,info=records('twins')
        self.assertEqual(len(rows),info['n'])
        history=set()
        for folder,keys in [('evidence',['mask']),('stress',['mask','changed']),('bridge',['alias_mask'])]:
            rr,_=records(folder)
            history.update(int(r[k]) for r in rr for k in keys)
            for k in ['source_map','target_map']:
                if k in rr[0]:
                    self.assertTrue({r[k] for r in rows}.isdisjoint(r[k] for r in rr))
        for k in ['source_map','target_map']:
            self.assertEqual(len({r[k] for r in rows}),len(rows))
        for r in rows:
            a,b=int(r['mask']),int(r['changed'])
            self.assertEqual(a.bit_count(),5)
            self.assertEqual(b.bit_count(),5)
            self.assertTrue({a,b}.isdisjoint(history))
            history.update((a,b))
            diff=p.bits(a^b).reshape(5,5)
            self.assertEqual(int(diff.sum()),10)
            self.assertFalse(diff[2].any())
            self.assertTrue((diff==diff[:,0:1]).all())
            self.assertEqual(r['same_bridge_used'],r['changed_bridge_used'])
            self.assertIn(p.decode(bytes.fromhex(r['sent'])),(None,a))
        for name in ['same','changed']:
            for arm,scores in info[name].items():
                for k in ('used','win'):
                    self.assertEqual(sum(int(r[name+'_'+arm+'_'+k]) for r in rows),scores[k])

if __name__=='__main__':
    unittest.main()
