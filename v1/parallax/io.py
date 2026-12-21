"""Atomic files, input identity and a local run journal."""
import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = Path(os.environ.get("PARALLAX_PILOT", ROOT.parent / "PARALLAX")).resolve()
RUNS = ROOT / "runs"
REPORTS = ROOT / "reports"
MANIFEST = "af1b37f317984d6c78f3da6c134574475c964047696dcfb1665e43e57e321531"
APEX = "73400418a90b136e552723104f1265dd8ade809c475faf9e8b8ffca26e88d224"
CORE = "89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453"
SCHEMA = "parallax/1"
FLOOR = 15_000_000_000
MAX_BYTES = 500_000_000


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def filehash(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.part")
    with tmp.open("wb") as f:
        f.write(data.encode("utf8") if isinstance(data, str) else data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return path


def dump(path, obj):
    return atomic(path, json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False,
                                  allow_nan=False) + "\n")


def verify(folder=PILOT):
    folder = Path(folder)
    index = folder / "SHA256SUMS"
    if filehash(index) != MANIFEST:
        raise ValueError("pilot checksum list mismatch")
    identities = {}
    for line in index.read_text("utf8").splitlines():
        sha, rel = line.split("  ")
        if filehash(folder / rel) != sha:
            raise ValueError("changed pilot input " + rel)
        identities[rel] = sha
    if len(identities) != 33:
        raise ValueError("incomplete input set")
    sources = read(folder / "SOURCES.json")
    for ref in sources:
        b = (folder / ref["src"]).read_bytes()
        blob = hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
        if digest(b) != ref["sha256"] or blob != ref["sha"]:
            raise ValueError("blob mismatch " + ref["src"])
    models = {}
    for name, size, sha in (("apex/w4.apex", 5008, APEX),
                            ("ascent/core28_v1.pico", 4888, CORE)):
        b = (folder / name).read_bytes()
        if len(b) != size or digest(b) != sha:
            raise ValueError("model mismatch " + name)
        models[name] = dict(bytes=size, sha256=sha)
    return dict(manifest=MANIFEST, listed=len(identities), git_blobs=len(sources),
                models=models, checksums=identities)


def environment():
    import numpy as np
    return dict(platform=platform.platform(), processor=platform.processor(),
                python=sys.version, numpy=np.__version__,
                blas=np.show_config(mode="dicts")["Build Dependencies"]["blas"]["openblas configuration"],
                threads={k: os.environ[k] for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                                                     "OMP_NUM_THREADS")})


def timestamp():
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def space(full=False):
    free = shutil.disk_usage(ROOT).free
    if free < FLOOR + 10_000_000:
        raise OSError(f"Free space {free} bytes below working threshold. Resume after freeing space.")
    if not full:
        return {"free_bytes": free}
    used = sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file())
    if used > MAX_BYTES - 5_000_000:
        raise OSError(f"Local project budget reached at {used} bytes")
    return dict(free_bytes=free, project_bytes=used, floor=FLOOR)


def mark(command, start, outputs, next_command, questions="", status="complete"):
    entry = dict(schema=SCHEMA, command=command, status=status, ended=timestamp(),
                 elapsed_s=round(time.monotonic()-start, 3), **space(True),
                 outputs={str(Path(p).relative_to(ROOT).as_posix()): filehash(p) for p in outputs},
                 open_questions=questions, next_command=next_command)
    with (RUNS / "ledger.jsonl").open("ab") as f:
        f.write(canonical(entry)+b"\n")
        f.flush()
        os.fsync(f.fileno())
    atomic(ROOT/"STATUS.md", f"""# PARALLAX v1

{entry['ended']} · {status} · {entry['elapsed_s']} seconds

Last command from v1 with the environment active

```sh
{command}
```

{questions}

Next reproducible command

```sh
{next_command}
```

{entry['project_bytes']:,} project bytes, {entry['free_bytes']:,} free bytes at this checkpoint.
Output SHA-256s, stage times and exceptions are in [the ledger](runs/ledger.jsonl).
""")
