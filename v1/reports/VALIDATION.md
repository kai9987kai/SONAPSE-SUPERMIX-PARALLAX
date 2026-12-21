# Validation guide

Use the [setup instructions](../README.md) first. The commands below read the released records or use isolated scratch space. They require the pinned Python environment unless noted. Start in `v1`.

## Reproduce the checks

```sh
python -B -m parallax doctor --pilot ../PARALLAX
python -B tools/provenance.py
python -B tools/receipts.py
python -B -m unittest discover -s tests -v
python -B tools/independent_score.py --profile confirm
python -B tools/independent_score.py --profile replication
python -B tools/verify_replays.py
python -B tools/verify_timing.py
python -B tools/check_tables.py
python -B tools/portable.py --vectors-only
python -B tools/secondary_score.py
```

The [verification record](verification.json) gives the final test count and links results by hash. The [test log](../runs/verification/tests.log) identifies the individual tests. A pass here means the software and records agree. The [mission decision](../VERDICT.md) has its own six criteria.

| Question | Direct check | Evidence |
|---|---|---|
| Did the original inputs change? | The checksum list is pinned outside the fixture. Check 33 file hashes, both fixed models and ten Git objects before and after the work. Repeat the pilot in a clean write location. | [Assembly](assembly.json), [first reproduction](../runs/pilot/manifest.json), [final reproduction](../runs/pilot-final/manifest.json), [archived controls](PILOT.md) |
| Can the calibration be justified? | Exercise all 512 small masks, 512 generated 5×5 cases and every two-stripe complement in both orientations. Compare anchored solutions with an independent graph solver. Exercise a stationary patch, indistinguishable movement, erasure, expiry and late conflict. | [Geometry tests](../tests/test_geometry.py), [reference solver](../parallax/reference.py) |
| What reaches the receiver? | Replay public prefixes, vary hidden or later inputs, compare factual hidden arrays with a fresh policy and check separate state. Exercise both direction orders, malformed words, all-clear versus absence, reset and simultaneous rejection. | [Controller tests](../tests/test_controller.py), [counterfactual tests](../tests/test_counterfactual.py), [wire contract](../parallax/packet.py) |
| Can a policy silently buy another observation? | Outside the selector reject a third probe, a late probe, a third forward or an unapproved move. Reconstruct command strings, debits and costs. Retain recomputation in the research-only replay control. | [External guard](../parallax/runner.py), [path contrasts](decision-paths.json), [counter checks](../tools/recheck.py) |
| Are the cases matched and resumable? | Interrupt a test stage, resume, compare one and two workers and reject a changed method list, altered row, missing method and duplicate. Reconstruct pilot exclusions and reversed mask pairs. | [Job tests](../tests/test_jobs.py), [inference and damage tests](../tests/test_inference.py), [frozen roster tests](../tests/test_protocol.py), [cold rebuild](rebuild-development.json) |
| Are the labels and scores independent of test choices? | Verify group and sensor separation, first eligible disagreement, restored outcomes, fresh integer readouts and seed aggregation. Compare tiny analytic panels, linked cluster draws, sparse-event guards and a second raw scorer. | [Label tests](../tests/test_counterfactual.py), [independent tests](../tests/test_independent.py), [coverage](coverage-linked.json), [confirmation](confirm-independent.json), [repetition](replication-independent.json) |
| Do the replay receipts match the raw cases? | Independently implement observations, motion, source bearing, noise, counters and terminal rules. Match the per-condition method dictionaries to original compressed payloads. A test deliberately changes an action while keeping summary counts equal. | [Simulator](../tools/recheck.py), [receipt reconciliation](../tools/verify_replays.py), [integrity tests](../tests/test_publication.py) |
| Do paired checks transfer to other tasks? | Recount reverse handoff, exact camera assignments, paid observations, zero-information twins, equal-horizon messages and the erasure diagnostic. Include scope and model limits. | [Extension tests](../tests/test_extensions.py), [recount tests](../tests/test_recount.py), [recount results](secondary-verification.json) |
| Do the deployed controllers agree? | Independently execute the Windows x64 and ARM64 receivers and donor calibrators. Compare whole trajectories, restore snapshots, exercise malformed packets and run bounds and undefined-behavior traps. Check changed-action and truncation failures on copied data. | [Native results and limits](../native/README.md), [host contract](native-contract.json), [portable fixture](portable.json) |
| Does the viewer display the data faithfully? | Open local files offline. Exercise controls, keyboard, nine viewport sizes, projections, original viewer and bound positions. Compare every replay frame against the separate decision and audit logs. | [Browser interactions](browser.json), [frame checks](viewer-frames.json), [viewer](../studio/index.html) |
| Can someone use the archive? | Check safe member paths, CRCs, detached and internal SHA-256 lists. Extract into a new directory, reconstruct the dependency from its local wheel records, run the first command and tests, reproduce the ZIP and compare evidence. | [Archive tests](../tests/test_verification.py), [release tool](../tools/release.py), [clean extraction](../tools/cleanroom.py) |

The [confirmation simulator check](recheck-confirm-all.json) matched all 14,336 donor rows and 634,880 receiver rows. The [second sample](recheck-replication-all.json) matched another 1,536 donors and 25,984 receiver rows. The 992 replay batches cover all methods. The C comparisons cover the two deployed choices, including an additional 27 invalid-packet tests across development and both held-out samples. The standalone scorer reproduced all six decisions for [confirmation](confirm-independent.json) and [internal replication](replication-independent.json). The largest difference in the adjusted bounds was below 1.5 × 10⁻¹⁴ percentage points.

The archive verifier writes `dist/verification.json` beside the ZIP after building it. That detached record identifies the ZIP it tested. Its own hash cannot be embedded back into the same ZIP without changing the archive.

## Limits of independence

The simulator replay shares the layout generators, fixed checkpoints and controller implementations. The stand-alone statistical scorer reads the raw rows without importing study code. The numerical C builds use the same model and compiler family. Chrome and Chromium share a rendering engine. The second study sample has different devices and layouts but the same researchers and checkpoints. None is an external replication.
