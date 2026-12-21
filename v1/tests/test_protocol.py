import copy
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

from parallax.protocol import check_recipe, verify_lock, FREEZE
from parallax.audit import validate_row, physics, check_cell
from parallax.io import RUNS,ROOT,read
from parallax.learning import decode_artifact
from parallax.partition import cohort,records
from parallax.suite import batch
from parallax.jobs import unpack
from parallax.statistics import Panel,decision,factorial
from parallax.worlds import conditions,load_target


class LockedEngine(unittest.TestCase):
    def test_scorer_imports(self):
        cmd="import sys,parallax.scoring;assert not set(('parallax.controls','parallax.memory','parallax.selector','parallax.paired','parallax.runner','parallax.training'))&sys.modules.keys()"
        subprocess.run([sys.executable,"-B","-c",cmd],check=True,cwd=ROOT)

    def test_exact_roster(self):
        cfg=read(ROOT/"configs/confirm.json")
        check_recipe(cfg)
        bad=copy.deepcopy(cfg)
        bad["test_family"].reverse()
        self.assertRaises(ValueError,check_recipe,bad)
        if (FREEZE/"protocol.json").exists():
            self.assertEqual(verify_lock()["config"],cfg)
        g=cohort("smoke")
        donors=read(RUNS/"smoke"/"donors.json")
        models={m:decode_artifact((ROOT/"models"/(m+".px")).read_bytes()) for m in cfg["models"]}
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            f=Path(td)
            batch((f,"unsealed-smoke",0,g,donors,cfg["methods"],cfg["L"],models,{}))
            rows=list(unpack(f/"00000.jsonl.gz"))
            iterator=iter(rows)
            for group in g:
                w=load_target(group)
                for name in conditions(group):
                    cell=[next(iterator) for m in cfg["methods"]]
                    check_cell(cell,cfg["methods"],cfg["L"])
                    for r in cell:
                        self.assertEqual(r["r"],name)
                        validate_row(r,group,donors[group["id"]])
                        physics(w,group,r)
            self.assertIsNone(next(iterator,None))
            panel=Panel(g,rows)
            test=decision(panel,cfg["C"],cfg["L"],cfg["B"],50000)
            self.assertEqual(len(test["tests"]),6)
            self.assertEqual(len(factorial(panel)),11)
