# SONAPSE × SUPERMIX PARALLAX v1

[Play a mission](https://huggingface.co/spaces/Kai9987kai/SONAPSE-SUPERMIX-PARALLAX) · [Download v1](https://huggingface.co/Kai9987kai/SONAPSE-SUPERMIX-PARALLAX/resolve/v1.0.0/dist/PARALLAX-v1.zip?download=true) · [Models and C99](https://huggingface.co/Kai9987kai/SONAPSE-SUPERMIX-PARALLAX) · [Episode data](https://huggingface.co/datasets/Kai9987kai/SONAPSE-SUPERMIX-PARALLAX) · [Research report](v1/REPORT.md)

**Can four bytes of advice help a navigator on a different map?** A frozen APEX courier sends its estimate of faulty sensor cells to PICO Core28. PICO has 60 moves to collect five resources. Every move spent checking the message comes out of that budget.

**The mapper remains the reference.** Advice helped when the same faulty sensor stayed in use. When whole rows or columns changed, the two-memory controller lost more missions than it rescued. It passed one of six criteria in confirmation and zero in the separate internal repetition.

[![Case 410. The two controllers receive the same map, choose different first moves and finish with different outcomes.](release/replay.png)](https://huggingface.co/spaces/Kai9987kai/SONAPSE-SUPERMIX-PARALLAX)

To explore offline, open `v1/studio/index.html` directly. Try **#259** for a rescue, **#410** for a late correction and **#2851** for a blocked route. Press Space to play and the arrow keys to step. The maps show the evaluator’s view. The controllers receive only the observations described in the [protocol](v1/PROTOCOL.md).

## What happened

| Confirmation endpoint | Two memories | Mapper | Difference in percentage points |
| --- | ---: | ---: | ---: |
| Same faulty sensor | 3,462 / 4,096 | 3,344 / 4,096 | +2.8809 |
| Structured replacement | 4,606 / 6,144 | 4,746 / 6,144 | −2.2786 |
| Healthy sensor | 3,519 / 4,096 | 3,580 / 4,096 | −1.4893 |
| Primary joint score | 81.9082% | 81.8573% | +0.0509 |

The joint score weights the sender and receiver equally and averages four regimes after accounting for repeated layouts. Its adjusted lower bound on the difference was −0.2024 points. A shuffled-label control scored higher than the trained selector. These simulations provide no evidence of a general learning advantage or real-world safety. See the [six decisions](v1/VERDICT.md), [controls](v1/reports/COMPARISONS.md) and [failure cases](v1/NEGATIVE_RESULTS.md).

## Verify the release

From a checkout, use Python 3.12. This first check needs only the standard library.

```sh
python -B release/verify.py
```

The [inventory](SHA256SUMS) covers all 8,867 original files under `PARALLAX/` and `v1/`. The [ZIP checksum](release/PARALLAX-v1.zip.sha256) is `0d365747211159b4a4184c3033efb6466cfab8989a537053448fff04ef15d5d2`. Verify a downloaded archive with `python -B release/verify.py --zip PARALLAX-v1.zip` in this checkout. The [clean extraction receipt](release/verification.json) records a byte-identical rebuild.

Keep the pilot and v1 folders side by side. For a fresh CPU run, use a virtual environment with NumPy 2.3.5 and at least 15 decimal GB free. The [setup guide](v1/README.md) includes PowerShell and Unix commands.

```sh
cd v1
python -m pip install -r requirements.txt
python -B -m parallax doctor --pilot ../PARALLAX
python -B tools/provenance.py
python -B -m unittest discover -s tests -v
python -B tools/rebuild.py --until smoke
```

## Explore the evidence

- [Locked confirmation](v1/reports/confirm-results.json) contains 634,880 receiver episodes across 20 methods. The [internal repetition](v1/reports/replication-results.json) adds 25,984 episodes across seven methods. Keep these panels separate.
- [Raw results](v1/runs/), the [field guide](v1/reports/DATA_GUIDE.md) and [standalone scorer](v1/tools/independent_score.py) support independent recounts. [Parquet export](release/export_dataset.py) recreates the Hub tables with PyArrow 23.0.1 and compares every row to its source.
- [Five compact selectors](v1/models/) accompany the [training records](v1/reports/training.json). The prespecified candidate is the fixed `benefit` rule. The C99 bundle implements that rule and the mapper. [Run its standalone check](v1/export/c99/verify/README.md).
- [Engineering checks](v1/reports/VALIDATION.md) include a second simulator, native replay and browser checks. The second simulator shares the original controllers. Neither that check nor the internal repetition constitutes independent external replication.

The original [pilot](PARALLAX/README.md) and [local study](v1/STATUS.md) are preserved as recorded. Their planning and local-delivery notes predate publication. This repository adds the root inventory, cover page and `release/` materials outside the original archive. [Source identities](v1/SOURCE_MANIFEST.json) and [upstream notices](v1/UPSTREAM_NOTICES.md) document the component-specific terms and credits. No new blanket license is applied.
