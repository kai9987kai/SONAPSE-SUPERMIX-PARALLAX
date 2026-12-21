"""Run the immutable kit in place with logs and all writes outside the fixture."""
import os
import subprocess
import sys
import time

from .io import PILOT, REPORTS, RUNS, dump, environment, mark, space, timestamp, verify


def reproduce(final=False):
    start = time.monotonic()
    space(True)
    folder = RUNS / ("pilot-final" if final else "pilot")
    folder.mkdir(exist_ok=True)
    info = dict(start=timestamp(), inputs=verify(), environment=environment(), commands=[])
    if not sys.version_info[:2] == (3, 12) or info["environment"]["numpy"] != "2.3.5":
        raise ValueError("Use Python 3.12 and numpy==2.3.5")
    results = []
    for cmd, name in [(["-m", "unittest", "-v", "test_research"], "tests"),
                      (["reproduce.py"], "reproduction")]:
        path = folder/(name+".log")
        with path.open("wb") as f:
            r = subprocess.run([sys.executable, "-B", *cmd], cwd=PILOT, stdout=f,
                               stderr=subprocess.STDOUT,
                               env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1",
                                    "PYTHONUNBUFFERED":"1"})
        info["commands"].append(dict(args=cmd, returncode=r.returncode))
        results.append(path)
        tail = path.read_text("utf8")
        print(tail[-420:], flush=True)
        if r.returncode or "Ran 9 tests" not in tail or (
                name == "reproduction" and "All four CSV files reproduced exactly." not in tail):
            dump(folder/"failure.json", info)
            raise RuntimeError(f"Inspect {path}")
    if info["inputs"] != verify():
        raise ValueError("pilot mutated")
    info.update(end=timestamp(), seconds=time.monotonic()-start, unique_tests=9, csv_matches=4)
    results.append(dump(folder/"manifest.json",info))
    mark("python -m parallax.reproduce"+(" --final" if final else ""),start,results,
         "python -m unittest discover -s tests -v" if final else
         "python -m parallax replay --panel stress --case 26 --both",
         "Same frozen checkpoints. Reproduction does not establish generalisation.")


if __name__ == "__main__":
    reproduce("--final" in sys.argv)
