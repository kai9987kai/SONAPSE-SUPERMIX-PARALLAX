"""Export and read back the two frozen panels as Hugging Face Parquet tables.

From the project root, run python -B release/export_dataset.py --out release/data
with Python 3.12 and pyarrow==23.0.1. Use a fresh destination. This does not
train models, run the simulation, or edit the study's evidence.
"""
import argparse
import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from verify import ROOT, check, require

PANELS = {"confirm": (14_336, 634_880, 20), "replication": (1_536, 25_984, 7)}
BATCH = 32_768


def read_json(path):
    return json.loads(path.read_bytes())


def write_and_compare(path, stream):
    """Compare every exported record with a second read of its inputs."""
    count = 0
    schema = None
    writer = None
    try:
        for chunk in stream():
            if schema is None:
                schema = pa.Table.from_pylist(chunk[:1]).schema
                if "post_reject" in schema.names:
                    schema = schema.set(schema.get_field_index("post_reject"),
                                        pa.field("post_reject", pa.int64(), nullable=True))
                writer = pq.ParquetWriter(path, schema, compression="zstd", compression_level=6)
            require(all(row.keys() == chunk[0].keys() for row in chunk)
                    and set(schema.names) == set(chunk[0]), f"Schema drift in {path}")
            table = pa.Table.from_pylist(chunk, schema=schema)
            count += len(chunk)
            writer.write_table(table)
    finally:
        if writer is not None:
            writer.close()
    saved = pq.ParquetFile(path)
    require(saved.metadata.num_rows == count > 0, "Output count changed")
    for i, chunk in enumerate(stream()):
        require(saved.read_row_group(i).to_pylist() == chunk, f"Read-back mismatch {path} batch {i}")
    result = dict(rows=count, bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest())
    print(path.name, result, flush=True)
    return result


def panel(split, target):
    folder = ROOT / "v1" / "runs" / split
    groups = read_json(folder / "groups.json")["groups"]
    donors = read_json(folder / "donors.json")
    arms = read_json(folder / "locked" / "config.json")["methods"]
    ng, nr, na = PANELS[split]
    require(len(groups) == len(donors) == ng and len(set(arms)) == na, "Wrong panel")
    with (ROOT / "v1" / "reports" / f"{split}-outcomes.csv").open(encoding="utf-8", newline="") as f:
        expected = {(r["method"], r["regime"]): (int(r["n"]), int(r["wins"]))
                    for r in csv.DictReader(f)}

    def contexts():
        rows = []
        for index, (g, d) in enumerate(zip(groups, donors, strict=True)):
            require(g["id"] == d["g"] == index and g["split"] == split, "Unpaired donor")
            # A string preserves the exact unsigned event seed in JavaScript and SQL clients.
            sender = {"sender_" + k: v for k, v in d.items() if k != "g"}
            rows.append(dict(g, event=str(g["event"]), **sender))
        yield rows

    def episodes():
        counts, wins, seen = Counter(), Counter(), set()
        batch = []
        fields = ("cluster", "family", "topology", "repeat")
        for shard in sorted((folder / "locked").glob("*.jsonl.gz")):
            with gzip.open(shard, "rb") as f:
                for line in f:
                    row = json.loads(line)
                    k = row["g"]
                    key = (k, row["r"], row["m"])
                    require(key not in seen and row["m"] in arms and 0 <= k < ng, "Invalid key")
                    seen.add(key)
                    require(row["D"] == donors[k]["win"] and len(row["path"]) == row["steps"],
                            "Wrong donor or path length")
                    cell = (row["m"], row["r"])
                    counts[cell] += 1
                    wins[cell] += row["win"]
                    context = {name: groups[k][name] for name in fields}
                    require(not (context.keys() & row.keys()), "Reserved context key")
                    # Only the two dual-history factorial arms have a matched single
                    # history. Null means inapplicable, -1 means no divergence.
                    require(("post_reject" in row) == (row["m"] in ("I2", "D2")),
                            "Unexpected matched continuation")
                    batch.append({"g": k, "r": row["r"], "m": row["m"], "win": row["win"],
                                  "steps": row["steps"], **context, "post_reject": None, **row})
                    if len(batch) == BATCH:
                        yield batch
                        batch = []
        if batch:
            yield batch
        require(len(seen) == nr, "Incomplete study")
        require({key: (n, wins[key]) for key, n in counts.items()} == expected,
                "Published cell counts or wins disagree")

    return {name: write_and_compare(target / name, source) for name, source in (
        (f"contexts-{split}.parquet", contexts), (f"episodes-{split}.parquet", episodes)
    )}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "release" / "data")
    target = parser.parse_args().out
    check(lambda name: (ROOT / name).read_bytes())
    target.mkdir(parents=True, exist_ok=False)
    tables = {}
    for split in PANELS:
        tables.update(panel(split, target))
    metadata = dict(pyarrow=pa.__version__, tables=tables)
    (target / "inventory.json").write_bytes((json.dumps(metadata, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
