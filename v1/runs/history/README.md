# Superseded material

Use the [current viewer](../../studio/index.html), [current development table](../../reports/development.csv) and [current export](../../export/c99/) for the experiment. This folder retains earlier versions solely to resolve historical hashes in the [append-only journal](../ledger.jsonl).

- The first development table and JSON were reconstructed from their original deterministic inputs without the later fitted rows. Both byte digests match the first journal entries exactly.
- The initial C export manifest matches the older [byte-map implementation](../native-byte/). The current implementation packs the map more tightly and has separate timing and parity records.
- The first browser check and HTML are retained for traceability. That HTML placed its zero marker at the right edge of a right-aligned cell. The corrected version positions the marker at 50% and checks all plotted endpoints against the data in both browsers. The frozen output table and decisions are identical.

Two superseded timing-bearing development documents have historical hashes in [the receipt](../../reports/runtime-cost.json) without a matching archived payload. Their present versions are verified. The source-only rebuild compares all development observations, signed training targets and model bytes, excluding wall time from performance comparisons.
