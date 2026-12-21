# SONAPSE × SUPERMIX PARALLAX v1

Can a frozen courier teach a different controller how to read a faulty sensor in four bytes? This CPU-only experiment measures what happens when that advice is still right, becomes stale, or conflicts with a changing map.

**Result · 1 of 6 criteria passed.** Against the local mapper, the benefit rule improved retained-sensor completion by 2.8809 percentage points and reduced structured-swap completion by 2.2786. The joint difference was +0.0509 points, with an adjusted lower bound of −0.2024. The simpler axis rule and a shuffled-label control both scored higher. No promotion. [Read the tables](reports/COMPARISONS.md) or [replay the blocked maze](studio/index.html?group=2851&regime=structured).

**Open [the offline viewer](studio/index.html)** in a browser. Choose Rescue, Loss or Tie to inspect matched missions. Use the arrow keys to step, Space to play, and the event buttons to jump to the first divergent action, rejection or local identification. The amber map panel is evaluator information. The controller gets only its packet and 55 observations per tick. Results compare 20 methods. Projections reweight existing outcomes.

[Decision](VERDICT.md) · [Research report](REPORT.md) · [Negative results](NEGATIVE_RESULTS.md) · [Protocol](PROTOCOL.md) · [Validation guide](reports/VALIDATION.md) · [Current status](STATUS.md) · [Native integration](native/README.md)

## First run

Keep `PARALLAX/` and `v1/` beside each other. Open the extracted directory containing both folders. Use Python 3.12 and NumPy 2.3.5. The pilot, models, offline evidence and optional reference code are included. No server, login, GPU, paid service or model download is required. Preserve at least 15 decimal GB free on the working drive. Use a short extraction path on Windows. The small core dependency is the only package in [requirements.txt](requirements.txt). Skip installation if that version is already available. For offline installation from a matching cached wheel, add `--no-index --find-links PATH_TO_WHEELS` to pip.

### Windows PowerShell

For this existing laptop workspace, use its pinned interpreter directly. The global Python installation has a different NumPy version.

```powershell
Set-Location -LiteralPath 'v1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$py = (Resolve-Path -LiteralPath '.venv\Scripts\python.exe').Path
& $py -B -m parallax doctor --pilot ../PARALLAX
& $py -B tools/provenance.py
& $py -B -m unittest discover -s tests -v
& $py -B tools/independent_score.py --profile confirm
& $py -B tools/independent_score.py --profile replication
& $py -B tools/secondary_score.py
& $py -B tools/verify_replays.py
Invoke-Item -LiteralPath 'studio\index.html'
```

In a fresh extraction, start in the folder containing both directories. A new virtual environment goes **outside** both folders. The archive does not include the laptop environment.

```powershell
py -3.12 -m venv .parallax-env
$py = (Resolve-Path -LiteralPath '.parallax-env\Scripts\python.exe').Path
Set-Location -LiteralPath v1
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
& $py -m pip install -r requirements.txt
& $py -B -m parallax doctor --pilot ../PARALLAX
& $py -B tools/provenance.py
& $py -B tools/receipts.py
& $py -B -m unittest discover -s tests -v
& $py -B tools/rebuild.py --until smoke
& $py -B tools/independent_score.py --profile confirm
& $py -B tools/independent_score.py --profile replication
& $py -B tools/secondary_score.py
```

### Linux or macOS

The portable code path is provided for these hosts. Recorded execution was on Windows 11 on Arm using CPython 3.12.10 x64. Free-space, numerical build and fingerprint checks are intentional. Use the independent scorer to inspect archived evidence on a different host. Platform-specific re-execution can expose floating-point differences.

```sh
python3.12 -m venv .parallax-env
. .parallax-env/bin/activate
cd v1
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
python -m pip install -r requirements.txt
python -B -m parallax doctor --pilot ../PARALLAX
python -B tools/provenance.py
python -B tools/receipts.py
python -B -m unittest discover -s tests -v
python -B tools/rebuild.py --until smoke
python -B tools/independent_score.py --profile confirm
python -B tools/independent_score.py --profile replication
python -B tools/secondary_score.py
```

The first command verifies the original checksum list, all 33 listed items, ten Git objects and both model files. Provenance also checks 55 vendored objects, the selector artifacts, source snapshot, seed commitment and [source manifest](SOURCE_MANIFEST.json). Receipts verify current journal outputs, raw shard hashes, stage seals and trace inventories. The two standalone scores read the raw payloads without importing any PARALLAX module. They reproduce every D/R/J rate and all six simultaneous decisions separately. Read [the run ledger](runs/ledger.jsonl) for historical version changes.

## Reproduce without disturbing evidence

After setup, examples below use `python` from an activated environment. On PowerShell, use `& $py` in place of `python`. All paths are relative to `v1`. Keep `PYTHONDONTWRITEBYTECODE=1` set, including for subprocesses.

**Default reproducibility path.** Work in place with the read-only doctor, provenance and standalone scores. Run an isolated cold rebuild for the profiles below. It starts with no generated groups, outcomes or fitted models. The longer version compares all development rows and fitted artifacts with this release and excludes both locked cohorts.

```sh
python -B tools/rebuild.py --until smoke
python -B tools/rebuild.py --until development --workers 1
python -B tools/recheck.py --profile confirm
python -B tools/recheck.py --profile replication
```

The last two commands use separate observation and movement equations with the released controllers. The default sample spans the first and last group in each family, topology and stress assignment. Add `--all --workers 2` for every decision. Optional `--record` writes resumable hash-bound equality checks in a working extraction. A changed decision stops verification. These are checks of existing evidence, never additional independent observations.

**Fresh development.** To run each stage yourself, first use `python -B tools/rebuild.py --dest ../work --init-only` from a complete extraction, then change into `../work/v1`. The destination must be new. It contains the verified sources, pilot and original selection design only. The source-only experiments need the earlier profiles to build the exclusion sets. Run the following in order. On either platform start with one worker.

```sh
python -B -m parallax doctor --pilot ../PARALLAX
python -B -m parallax.reproduce
python -B -m parallax replay --panel stress --case 26 --both
python -B -m parallax replay --panel twins --case 19 --both
python -B -m parallax run --profile smoke
python -B -m parallax audit --profile smoke
python -B -m parallax run --profile profile --groups 128
python -B -m parallax audit --profile profile
python -B -m parallax.cost
python -B -m parallax run --profile development --groups 512 --through external --workers 3
python -B -m parallax mechanism --workers 3
python -B -m parallax analyse --profile development
python -B -m parallax headroom
python -B -m parallax train --workers 3
python -B -m parallax analyse --profile development
python -B -m parallax power
python -B -m parallax.lineage
```

`--through external` includes the licensed specialist baselines on validation. Omitting it stops at fixed rules. The first development analysis records the deterministic selection. Training checks the two-point headroom threshold before fitting. The second analysis compares the five fitted artifacts against the original rule. Avoid running these writers over the released research tree. Timing and selection reports are part of the original lock.

**Original frozen operations.** Use the next block in a disposable extraction of this release to check existing evidence. The runner resumes only with the exact locked environment and matching configuration. On another host, skip the two `run` commands and use the audit, score and replay paths. Freezing in a new development tree instead creates a **different experiment** with its own seed and timestamp. Do not merge the resulting observations into this study or describe them as this confirmatory sample.

```sh
python -B -m parallax freeze --config configs/confirm.json
python -B -m parallax run --profile confirm --frozen --resume --workers 3
python -B -m parallax audit --profile confirm
python -B -m parallax report --profile confirm
python -B tools/independent_score.py --profile confirm --write
python -B -m parallax run --profile replication --frozen --resume --workers 3
python -B -m parallax audit --profile replication
python -B -m parallax report --profile replication
python -B tools/independent_score.py --profile replication --write
```

Each completion marker covers a gzip payload under its configuration digest. Never delete failed records or change a digest to bypass a refusal. A job interrupted between atomic writes can be resumed using the identical command. The audit checks group count, order, case identities, split separation, layout fingerprints, sender linkage, probe and inference budgets, command physics and paired coverage. The score operation requires an audit and refuses a changed report.

## Inspect decisions and secondary studies

The [pilot analysis](reports/PILOT.md), [random replay](reports/stress-26.md) and [structured replay](reports/twins-19.md) reproduce the legacy order and its original fallback. Fresh arms use matched fallback. For the released samples, [the index](runs/traces/confirm/index.json) records the first failure of each method in each condition with a failure, plus selected examples. Files ending `.agent.json.gz` contain the replay log. Files ending `.audit.json.gz` include the physical state and hidden truth. Each tick is zero-based. The indexed Courier files include beacon bytes decoded to floats, motion, packet formation and a separate physical trajectory.

```sh
python -B -m parallax trace --profile development --group 255 --regime structured --method benefit
```

Separate entry points for the post-score checks follow. The reverse and camera studies have their own plans. The matched message and erasure studies reuse the indicated groups for diagnostics. Do not pool them with the locked score.

```sh
python -B -m parallax.diagnostics --profile confirm
python -B -m parallax.diagnostics --profile replication
python -B -m parallax reverse --workers 2
python -B -m parallax exchange
python -B -m parallax messages --workers 2
python -B -m parallax.erasure --profile development
python -B -m parallax.erasure --profile confirm
python -B -m parallax.erasure --profile replication
python -B -m parallax.coverage
python -B -m parallax studio --profile replication
python -B -m parallax studio
python -B tools/comparisons.py
python -B tools/decision_paths.py
python -B tools/secondary_score.py
python -B tools/check_tables.py
python -B tools/verify_replays.py
```

Use `--write` with `tools/decision_paths.py` and `tools/secondary_score.py` for a new receipt in a working copy. The path check compares recorded commands and diagnostic debits. The secondary scorer independently reconstructs the three-observation message, checks the reverse and erasure tables, enumerates all 24 assignments of four cameras for all 256 orders, and recounts every held-out delivery. It shares only the archived inputs, benchmark loaders and AXF1 classifiers with the camera experiment. The last two commands check table transcription and match replay digests to the raw trajectories.

The optional deployment commands need a C99 compiler. See [native instructions and limits](native/README.md). Parity receipts are environment-bound. Use a source-only working copy to port to a different architecture. Export regenerates the deployment bundle and measurements.

```sh
python -B -m parallax export --format c99
python -B tools/test_native.py
python -B tools/portable.py
python -B -m parallax parity --profile development --workers 1
python -B -m parallax parity --profile confirm --workers 1
python -B -m parallax parity --profile replication --workers 1
python -B -m parallax.device_timing
python -B tools/post_timing.py
python -B tools/verify_timing.py
python -B -m parallax.reproduce --final
```

The device timing command specifically targets Windows ARM64. The browser harness is optional, with [a separate pin](tools/browser-requirements.txt). It needs Playwright and installed browsers. Run `python -B tools/test_browser.py --browser chromium --browser chrome` to exercise the final local web page and original viewer. Run `python -B tools/framecheck.py --browser chromium --browser chrome` to compare the rendered maps, sensor cells, decisions and budgets at every slider position against the separate compressed logs. Both checks use temporary offline contexts.

## Find the evidence

The [data guide](reports/DATA_GUIDE.md) explains the join keys, timing fields, wire format and sampler. It includes a short script to extract all matched recipient counts without importing a controller.

| Artifact | Purpose |
|---|---|
| [Pilot](../PARALLAX/README.md), [input checks](runs/pilot/manifest.json), [final reproduction](runs/pilot-final/manifest.json) | Original and final verification of identical files |
| [Selection design](reports/selection-design.json), [development scores](reports/development.csv), [attribution](reports/attribution.json) | Separating timing, memory, movement, information and training |
| [Forks](reports/headroom.json), [training](reports/training.json), [power](reports/power.json), [coverage](reports/coverage-linked.json) | Training-only opportunities, frozen seeds and statistical limitations |
| [Internal freeze](runs/freeze/protocol.json), [recipe](configs/confirm.json) | Exact code, models, inputs and estimands |
| [Confirmation](reports/confirm-results.json), [observed rates](reports/confirm-outcomes.csv), [every rescue and loss](reports/confirm-discordance.csv) | Registered tests and matched outcomes |
| [Mechanisms](reports/MECHANISMS.md), [paths](reports/decision-paths.csv), [all condition tables](reports/COMPARISONS.md) | History, timing, intervention and learning contrasts |
| [Separate repetition](reports/replication-results.json), [rates](reports/replication-outcomes.csv), [rescues and losses](reports/replication-discordance.csv) | Same checkpoints on different maps and sensors |
| [Reverse handoff](reports/reverse.json), [camera exchange](reports/exchange.json), [message controls](reports/message-controls.json) | Exploratory evidence |
| [Exploratory results](reports/EXTENSIONS.md), [separate recount](reports/secondary-verification.json) | Costs, negative controls, scope of the transfer claim |
| [Full confirmation replay](reports/recheck-confirm-all.json), [replication replay](reports/recheck-replication-all.json) | Every method under separate observation and movement equations |
| [Source list](SOURCE_MANIFEST.json), [notices](UPSTREAM_NOTICES.md), [related work](reports/RELATED_WORK.md) | Reuse, attribution and scope |
| [Recorded costs](reports/runtime-cost.json), [tests](reports/verification.json), [browser controls](reports/browser.json), [rendered frames](reports/viewer-frames.json) | Engineering evidence |
| [Standalone C replay](export/c99/verify/README.md), [Windows builds and results](reports/portable.json) | Sender and receiver integration checks without the Python simulator |

## Archive integrity

Keep the ZIP beside its detached `.zip.sha256` file. From a clean extraction run `python -B tools/release.py --verify PATH_TO_ZIP`. This validates the archive hash, paths, every CRC, and the embedded root `SHA256SUMS` covering all payload files. The pilot keeps its own different checksum list. Treat both as byte-preserving inputs. Disable line-ending conversion when importing them into source control.

`python -B tools/release.py` produces a deterministic `dist/PARALLAX-v1.zip` from a pristine release tree. `python -B tools/cleanroom.py --include-raw` rebuilds the ZIP in a fresh temporary tree, checks member bytes, validates the first command and tests, repeats smoke, recomputes both audited reports and standalone scores, samples the alternate simulator and regenerates the viewer. It copies the installed NumPy payload after checking its wheel records. The detached verification receipt stays outside the ZIP. All operations are local.
