# PARALLAX v1 status

**Local study complete. No promotion.** [The six tests](VERDICT.md) passed 1/6 on confirmation and 0/6 in the separate internal repetition. Keep the local mapper as the reference. [Open the viewer](studio/index.html) or [start with the report](REPORT.md).

## Evidence checkpoint at 2026-12-21T16:46:07+00:00

- Both pilot runs passed nine overlapping tests and matched the same four CSVs. All 57 v1 tests passed. The sealed core has 39 files. The 15 GB free-space floor held at every recorded checkpoint.
- Both independent-equation replays matched all 660,864 receiver rows. Windows x64 and ARM64 passed the sender and two deployed receiver checks. Chrome and Chromium passed all 1,830 replay positions each.
- From the initial pilot start at 2026-12-21T12:30:08+00:00 to this checkpoint, 4 h 15 min 59 s elapsed including gaps. Confirmation spanned 5,294 s. Project storage was 113,829,002 bytes including local scratch files. Free space was 16,795,750,400 bytes. The minimum journal reading was 16,461,549,568 bytes.
- The [ledger](runs/ledger.jsonl) contains 56 completed operations and 129 current output hashes. The [cost report](reports/runtime-cost.json) identifies superseded versions. Two previous timing-bearing reports survive only by digest. No jobs need resuming.

Last completed evidence command from v1

    python -B tools/receipts.py

| Record | SHA-256 |
|---|---|
| [Source manifest](SOURCE_MANIFEST.json) | fcbbeb3b166b4f9d4f4f93b6fb19209c408e18d7dd33988cde1f0a1343a516f6 |
| [Combined checks](reports/verification.json) | 1ab99f5a0b5cd1c67d4cb14fb778fb51510f3d68f1c4d5c87e8e06ea600425e2 |
| [Journal and costs](reports/runtime-cost.json) | 828ce6325dc7677dfc8665175d983da575556873581af2602e4f0c942f601b30 |
| [Confirmation](reports/confirm-results.json) | 5b1ad2d313b113f36b51cb456a9c82dfa37e1a459d06189b31f0850211c404a7 |
| [Internal repetition](reports/replication-results.json) | 42eb2e83b72f9c26d6a678a0a2225dfb95b5d615ab25c7fcdcc05812d05dc363 |

The delivery checksum and clean-extraction result live beside the archive in dist, outside the hashed payload. To recheck the delivered ZIP from this workspace, run

    python -B tools/release.py --verify dist/PARALLAX-v1.zip

For an extracted copy, follow the [setup and verification guide](README.md). The open question is whether a budgeted response to repeated agreement can recover stalled missions without harming healthy performance. That requires fresh devices. There is no independent replication, demonstrated learning advantage or safety qualification.
