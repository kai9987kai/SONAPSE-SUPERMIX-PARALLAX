import copy
import hashlib
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from parallax.io import ROOT, RUNS, filehash, read, verify
from parallax.jobs import stage, verified
from parallax.partition import fixtures,pools,cohort,disjoint,unused
from parallax.worlds import Timeline,valid_layout,target,load_target,stream


class Jobs(unittest.TestCase):
    def test_uploads(self):
        identities=verify()
        self.assertEqual(len(identities["checksums"]),33)
        self.assertEqual(len(list(p for p in (ROOT.parent/"PARALLAX").rglob("*") if p.is_file())),34)
        for path in (ROOT/"upstream").glob("*/subset.json"):
            for r in read(path):
                data=(path.parent/r["path"]).read_bytes()
                self.assertEqual(hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest(),r["git_blob"])

    def test_exclusions(self):
        masks,_=fixtures()
        self.assertEqual(len(masks),1533)
        sets,reserved=pools(masks)
        self.assertEqual([len(p) for p in sets.values()],[478,729])
        excluded=set(masks)
        pairs=unused(excluded,sets,"row",162+256,random.Random(2))
        pairs+=unused(excluded,sets,"column",512,random.Random(4))
        self.assertEqual(len({m for p in pairs for m in p}),len(pairs)*2)
        groups=cohort("smoke")
        disjoint(groups,masks)
        a=next(g for g in groups if g["family"]=="row")
        clone=dict(a,id=50,source_hash="new",target_hash="new2",other=a["mask"],mask=a["other"])
        self.assertRaises(ValueError,disjoint,[a,clone])
        self.assertRaises(ValueError,disjoint,[a,dict(clone,cluster="other")])
        self.assertRaises(ValueError,disjoint,[a,dict(clone,cluster="other",mask=a["mask"],other=a["other"])])
        self.assertRaises(ValueError,disjoint,[a,dict(a,id=40)])
        self.assertTrue(all(g["mask"] not in reserved for g in groups if g["family"]=="ordinary"))

    def test_events(self):
        g=cohort("smoke")[2]
        for name in ("scene","missing","flicker","mid_swap","delay","false_wall"):
            tl=Timeline(g,name)
            a,b=tl.reset(),tl.reset()
            self.assertIsNot(a.walls,b.walls)
            self.assertEqual(tl.view(a)[0],tl.view(b)[0])
            for _ in range(9):
                tl.view(a)
                tl.view(b)
                a.step(2)
                b.step(1)
                self.assertEqual(a.walls.tolist(),b.walls.tolist())
            if name=="scene":
                self.assertFalse(a.walls[tuple(g["door"][1:])])
                self.assertTrue(tl.base.walls[tuple(g["door"][1:])])
                self.assertTrue(valid_layout(a))
        for i in range(8):
            w=target(i,"maze")
            self.assertTrue(valid_layout(w))
            self.assertEqual(len(w.res0),5)

    def test_interrupt_shards(self):
        groups=cohort("smoke")[:4]
        donors=read(RUNS/"smoke"/"donors.json") if (RUNS/"smoke"/"donors.json").exists() else None
        if donors is None:
            from parallax.runner import deploy
            donors=[deploy(g) for g in groups]
        with tempfile.TemporaryDirectory(dir=ROOT) as a, tempfile.TemporaryDirectory(dir=ROOT) as b:
            kwargs=dict(profile="mini",stage_name="test",groups=groups,donors=donors,
                        methods=("ES","I2"),extra=False,shard=2,root=Path(a))
            self.assertRaises(InterruptedError,stage,interrupt_after=1,**kwargs)
            first=Path(a)/"mini/test/00000.ok"
            sha=filehash(first)
            stage(**kwargs)
            self.assertEqual(filehash(first),sha)
            rows=list(verified(first.parent))
            self.assertEqual(len({(r["g"],r["r"],r["m"]) for r in rows}),len(rows))
            self.assertRaises(ValueError,stage,**dict(kwargs,methods=("D2",)))
            stage(**dict(kwargs,workers=2,root=Path(b)))
            self.assertEqual(rows,list(verified(Path(b)/"mini/test")))
            p=first.with_suffix(".jsonl.gz")
            p.write_bytes(p.read_bytes()[:-2])
            with self.assertRaises(ValueError):
                list(verified(first.parent))
