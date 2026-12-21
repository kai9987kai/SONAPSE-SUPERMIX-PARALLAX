# Upstream notices and reuse

The material here stays local. Reproducing this experiment does not grant new rights to third-party material or change the terms of the supplied pilot. Full upstream notices accompany the source. The [source manifest](SOURCE_MANIFEST.json) lists digests and origins. Git object IDs are verified from the blob header, original byte length and contents.

## User-supplied pilot

The [original kit](../PARALLAX/) is preserved, including line endings and binary models. The [inventory](../PARALLAX/SOURCES.json) names ten upstream objects and their SHA-256 values. The [kit checksum list](../PARALLAX/SHA256SUMS) covers 33 files. Its SHA-256 is af1b37f317984d6c78f3da6c134574475c964047696dcfb1665e43e57e321531. Numbered attachment names were reconciled by byte digest. The two empty package initializers were reconstructed as zero-byte files with the exact listed digest. See [assembly](reports/assembly.json).

| Origin | Use | Terms |
|---|---|---|
| [SONAPSE-SUPERMIX-APEX at 9c710e9](https://github.com/kai9987kai/SONAPSE-SUPERMIX-APEX/tree/9c710e9fd63c5dfece9331b2651b203eb7893839) | Original courier world, public sensor, visit memory, GRU runtime and W4 checkpoint | [Full MIT notice](../PARALLAX/apex/LICENSE) |
| [SONAPSE-PICO-ASCENT at 81e0e51](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/tree/81e0e51669c0667c80bf7016ff7dccf004269fb9) | Original GridWorld, Core28 loader, GRU and checkpoint | [Full MIT notice](../PARALLAX/ascent/LICENSE) |

The native export copies Core28 unchanged with its notices. APEX navigation stays in the supplied Python implementation. The bounded C99 receiver and sender estimator were implemented for PARALLAX.

## Comparison code

Each source subset has an adjacent subset.json containing repository, exact commit, original object ID, local SHA-256, size and path. Imported methods are run unmodified through narrow adapters.

| Origin | Exact use and constraints | Terms |
|---|---|---|
| [ASCENT at 81e0e51](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/tree/81e0e51669c0667c80bf7016ff7dccf004269fb9) | asce_c548 in filters.py on 55 values. Upstream packed-state estimate 548 B. | [MIT](upstream/SONAPSE-PICO-ASCENT/LICENSE) |
| [AION at 597c9da](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/tree/597c9daec944cf2bd0b48355bc81cc34de7a48e0) | ParticlePerceptionFilter and EgoConsensusV3Sentinel. Upstream component totals 18,144 B and 22,328 B including declared working space. | [MIT](upstream/SONAPSE-SUPERMIX-AION/LICENSE) |
| [Pico2-Prometheus at b517a50](https://github.com/kai9987kai/Pico2-Prometheus/tree/b517a506d51c2fc94a08afe6818781801c37b0d8) | AdaptiveSenseFilter in visual_odom_v2 mode. Declared capacity 8,224 B. | [MIT](upstream/Pico2-Prometheus/LICENSE) |
| [APEX at 0f060ae](https://github.com/kai9987kai/SONAPSE-SUPERMIX-APEX/tree/0f060aeb849634c0ef043ccdabadcdb814e0911c) | ColumnCalibration on APEX only. Its three persistent arrays total 33 B for one lane. This later revision supplies only the column routine and its licence. | [MIT](upstream/SONAPSE-SUPERMIX-APEX/LICENSE) |
| [AXIOM at 1817dd9](https://github.com/kai9987kai/SONAPSE-AXIOM/tree/1817dd936a937b3bb4e17b45033b10b26e7ee896) | Archived EX1 streams, integer assignment code, classifiers and courier environment. [Study source](upstream/SONAPSE-AXIOM/subset.json) and [runtime subset](supplement/axiom/source-index.json) | [Code licence](supplement/axiom/LICENSE) and separate data and model terms below |

Only the APEX diagnostic receives executed movement. The other filters receive PICO observations. Estimates for different filters follow their original conventions. [Attribution](reports/attribution.json) separately records direct array payloads in Python. They exclude interpreter overhead, nested sparse storage, allocator overhead and common model storage. These reference sizes cannot be substituted for measured native PARALLAX stack and state costs. The oversized controls were evaluated on the validation subset of the compatible fixed, replacement, clean, stale and scene conditions.

## AXIOM data and models

The assets below are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit remains with their authors and the UCI Machine Learning Repository. Neither the authors nor UCI endorse this study.

- E. Alpaydin and C. Kaynak (1998), [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49). The original count files are unchanged. [Source details and digests](supplement/axiom/datasets/optdigits/README.md).
- Mouldi Bedda and Nacereddine Hammami (2008), [Spoken Arabic Digit](https://doi.org/10.24432/C52C9Q). The AXIOM adaptation averages the 13 coefficients over eight relative time bins. It contains pooled float32 features. The loader deduplicates examples before use. [Transformation](supplement/axiom/datasets/speech/README.md) and [provenance](supplement/axiom/datasets/speech/provenance.json).
- Kai William Piper, SONAPSE-AXIOM, [FACES 0123](supplement/axiom/exports/AXIOM-FACES-0123/README.md) and [FACES 6789](supplement/axiom/exports/AXIOM-FACES-6789/README.md). Unchanged 4,976-byte AXF1 files. The accompanying cards document digit selection, feature adaptation, fitting and quantization. This experiment adds stream partitioning, case recombinations, paired scoring, a paid voice read and a separately fitted decision model. No original recognizer is updated. Retain these credits and the CC BY 4.0 terms for the data, models and adapted examples.

The supplied prompt and research notes are retained as provenance. Plans in those files describe intended work. Measured outputs and limitations are in the v1 reports.
