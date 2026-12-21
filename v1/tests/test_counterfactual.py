"""Recheck signed labels, observation-time inputs and bootstrap artifacts from every fork."""
import unittest

from parallax.io import ROOT,RUNS,REPORTS,read,canonical,digest,filehash
from parallax.jobs import verified,unpack
from parallax.partition import records
from parallax.worlds import conditions,PRIMARY,Timeline
from parallax.paired import controller
from parallax.learning import fit,export_artifact


class TrainingEvidence(unittest.TestCase):
    def test_all_eligible_decisions_and_export(self):
        folder=RUNS/"development"
        dataset=folder/"forks"
        design=read(dataset/"config.json")
        config=read(ROOT/"configs/development.json")
        stats=read(REPORTS/"headroom.json")
        meta=read(REPORTS/"training.json")
        groups=records("development")
        senders=read(folder/"donors.json")
        expected={(g["id"],r) for g in groups if g["split"]=="train" for r in conditions(g) if r in PRIMARY}
        actual={(x["g"],x["r"]):x for x in verified(folder/"choices")
                   if x["m"]==design["rule"] and (x["g"],x["r"]) in expected}
        self.assertEqual(set(actual),expected)
        self.assertEqual(design["parent"],filehash(folder/"choices/complete.json"))
        self.assertEqual(design["seeds"],config["training_seeds"])
        self.assertEqual(design["seeds"],meta["seeds"])
        self.assertEqual(len(set(design["seeds"])),5)
        seen=set()
        frames=[]
        positive=negative=0
        for j,path in enumerate(sorted(dataset.glob("*.jsonl.gz"))):
            marker=read(path.with_suffix(".ok"))
            self.assertEqual(marker["design"],digest(canonical(design)))
            self.assertEqual(marker["sha256"],filehash(path))
            self.assertEqual(marker["sha256"],stats["shards"][j])
            rows=list(unpack(path))
            self.assertEqual(marker["count"],len(rows))
            for row in rows:
                i,r,s=row["g"],row["r"],row["sample"]
                self.assertIn((i,r),expected)
                self.assertNotIn((i,r),seen)
                seen.add((i,r))
                agent=controller(design["rule"],design["fallback"])
                agent.reset(bytes.fromhex(senders[i]["packet"]))
                tl=Timeline(groups[i],r)
                world=tl.reset()
                prior=None
                eligible=None
                while not world.done and world.t<8:
                    frame,prior=tl.view(world,prior)
                    a=agent.step(frame)
                    if agent.feat is not None:
                        eligible=world.t
                        break
                    world.step(a)
                if eligible is None:
                    self.assertIsNone(s)
                    continue
                self.assertIsNotNone(s)
                self.assertEqual(s["t"],eligible)
                self.assertEqual(s["cluster"],groups[i]["cluster"])
                self.assertEqual(s["x"],[list(v) for v in agent.feat])
                self.assertEqual(s["prefix_calls"],agent.calls)
                self.assertEqual((a,agent.log["probe"]),(s["rule_cmd"],s["rule_diagnostic"]))
                self.assertNotEqual(s["local"],s["donor"])
                arms=s["outcomes"]
                indices=[(f["action"],f["probe"]) for f in arms]
                self.assertEqual(len(indices),len(set(indices)))
                self.assertEqual(indices[:4],[(k,k not in (s["local"],s["donor"])) for k in range(4)])
                self.assertEqual(indices[s["rule_i"]],(a,agent.log["probe"]))
                self.assertTrue(all(f["probes"]<=2 and eligible<f["steps"]<=60 for f in arms))
                self.assertEqual(s["y"],[v["win"]-arms[s["local"]]["win"] for v in arms[:4]])
                positive+=s["y"].count(1)
                negative+=s["y"].count(-1)
                for k in ("win","steps","probes"):
                    self.assertEqual(arms[s["rule_i"]][k],actual[i,r][k])
                frames.append(s)
        self.assertEqual(seen,expected)
        self.assertGreater(positive,0)
        self.assertGreater(negative,0)
        self.assertEqual(len({s["cluster"] for s in frames}),meta["fit_groups"])
        self.assertEqual(4*len(frames),meta["training_samples"])
        self.assertEqual(len(frames),stats["sampled"])
        retrained=fit(frames,meta["seeds"])
        self.assertEqual(set(retrained),set(meta["sizes"]))
        for name,model in retrained.items():
            stored=(ROOT/"models"/(name+".px")).read_bytes()
            self.assertEqual(export_artifact(model),stored)
            self.assertEqual(digest(stored),meta["sizes"][name]["sha256"])
