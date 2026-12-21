# Pilot reproduction and failure analysis

These archived panels motivated the test. They are excluded from selection and confirmation.

The supplied checksum list matched the expected `af1b37f317984d6c78f3da6c134574475c964047696dcfb1665e43e57e321531`. The 33 listed items, 10 upstream Git blobs, W4 and Core28 matched. Two package initializers were missing from the flattened attachments. Their expected Git blobs and SHA-256 both identified zero-byte files, which were reconstructed exactly. Numbered CSV and JSON filenames were assigned by digest. [Attachment mapping](assembly.json) · [first test log](../runs/pilot/tests.log) · [first reproduction](../runs/pilot/reproduction.log).

The host used x64 CPython 3.12.10 on Windows 11 on Arm, NumPy 2.3.5 and OpenBLAS 0.3.30 with one thread. The archive specified CPython 3.12.16. Despite the patch-level difference, nine unique tests passed and all four 256-row CSVs were reproduced byte-for-byte. The checks overlap inside the two pilot commands. The repetitions provide no additional sample size.

| Panel | Reproduced CSV SHA-256 |
|---|---|
| [Evidence](../../PARALLAX/evidence/episodes.csv) | 94bc6445bb5e6d86a42ed743767790d9d5c6179726d7fbbad820f076e1cc7834 |
| [Stress](../../PARALLAX/stress/episodes.csv) | 8d09cf38107217ee80d134b104b4758fe8bded844047f59809b087ec3b82b79e |
| [Bridge](../../PARALLAX/bridge/episodes.csv) | 0e7c210a646234c5715d77aa18e396ca4dfcacf30814c687315102ee306c26e0 |
| [Twins](../../PARALLAX/twins/episodes.csv) | 34cffaf91a63d0a593feadac17b401f2497d1be7443a6aed0b5ede90e55f0c01 |

## How the original use rule failed

The first passive transfer comparison was 152 versus 136 wins. On the follow-up random panel, 233 messages were complete and 23 abstained. Donors won 215 missions. On the two-row panel, there were 245 complete packets and 224 donor wins.

| Legacy receiver | Random retained | Random stale | Two-row retained | Two-row stale |
|---|---:|---:|---:|---:|
| Passive local | 148 | 153 | — | — |
| Local east–south | 165 | 172 | 167 | 170 |
| Trust | 185 | 32 | 176 | 13 |
| Immediate, revoke on evidence | 185 | 146 | 176 | 129 |
| Wait for a check | 162 | 153 | 169 | 142 |
| East check and commit | 164 | 172 | 172 | 44 |

The separate bridge CSV reused the random layouts. Its post-hoc row alias won 54 times. The archive used passive behavior on abstention in message arms while the east–south baseline still paid for its probes. Fresh comparisons explicitly match the selected fallback.

**[Stress 26](stress-26.md)** links source 75110027 to target 85220027. The donor failed but correctly sent `08 0a 40 03`. With retention the immediate receiver went west and north, obtained the full estimate at tick 2 and collected five in 21 moves. After replacement the corrected view sent it east into a wall. Nothing about the patch changed. Every subsequent command also hit a wall, so the rule never saw the informative translation needed to reject the hint. All 60 moves failed. Waiting moved west at tick 0, rejected at tick 1 and recovered the local mask at tick 2. It won in 21 moves. The replay matched 56 original outcome fields.

**[Twins 19](twins-19.md)** links source 76110020 to target 86220020. The courier returned successfully and sent `92 03 00 02`. Immediate use won in 33 moves with retention. On the swapped sensor it moved west, a translation whose horizontal residual agrees with both row masks. It then spent 59 moves colliding and never rejected. The east check also accepted at tick 1 and ultimately hit 57 walls. Waiting chose north, exposed a vertical inconsistency at tick 1 and won in 41 moves. All 38 archived fields matched.

The first example needs a move to reveal counterevidence. The second needs a move on the right axis. Neither observation licenses a general rule that every check is worth the lost task step. [Complete replay records](../runs/replays/) separate control inputs and physical outcomes.
