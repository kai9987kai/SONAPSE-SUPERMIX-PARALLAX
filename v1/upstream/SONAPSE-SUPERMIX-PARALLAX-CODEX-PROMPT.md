# SONAPSE × SUPERMIX PARALLAX
## Codex master implementation prompt · v1

Act as the lead research engineer for Kai Piper’s SONAPSE and SUPERMIX programme. Build, run, verify and document PARALLAX in this workspace. Start by inspecting the actual files and running the supplied pilot. Continue through implementation and evaluation. A design document, scaffold, or dashboard alone is incomplete.

**Research question.** Can an agent use a four-byte sensor correction learned by a different frozen controller, keep its advantage when the sensor still matches, and avoid losing missions when that correction has gone stale?

An APEX courier navigates to a resource and returns home. It learns something about its own 5×5 wall sensor, sends exactly one message, then disconnects. A PICO agent on an independently generated map must collect five resources in 60 moves. Sometimes it inherits the same faulty sensor. Sometimes it gets another. It receives no signal telling it which happened.

**Investigate one mechanism first.** Carry two recurrent memories along the same actual trajectory. One interprets observations locally and one applies the donor’s correction. Use agreement to keep moving. On disagreement, decide whether a different movement would produce evidence worth its cost. If advice fails, resume from the local memory accumulated along the path already taken. No physical action can be rewound.

The target is a falsifiable result, positive or negative. Start with the cheapest deterministic method that could solve the problem. Give simple software every opportunity to win. Separate improvements caused by information, memory, movement and learning.

## 1. Working agreement

- Read applicable `AGENTS.md` instructions and inspect the working tree. Preserve unrelated edits. Keep the original pilot, models, test files, licences, results and viewer byte-identical. Use a new sibling directory `v1/` for all work. Resume an existing v1 safely after inspecting its ledger. Never replace a user’s work just to get a clean run.
- Use local CPU execution, Python 3.12, NumPy and the standard library for the core. Use a C99 compiler for deployment tests when available. Use CPU-only optional dependencies only where they materially improve a test. Pin versions. Keep the first runnable path free of network services, cloud accounts and large downloads.
- Do not publish, push, open a public repository, spend money or modify upstream projects. Use local version control if already configured and appropriate. A content-addressed snapshot is sufficient for an experiment freeze. No need to create a GitHub repository.
- Work in short resumable stages. Keep a machine-readable run ledger and a short `v1/STATUS.md`. Record the last completed command, output hashes, open questions, time and storage used, and next exact command. Resume after interruption without double counting runs or changing the test cohort.
- On the owner’s Windows laptop preserve at least 15 GB free on the working volume. In a hosted sandbox record actual capacity, stream compact ledgers and avoid filling the filesystem. Set numerical library threads to one before importing NumPy in each worker. Start with one worker. Profile before scaling and avoid duplicating model data.
- If optional infrastructure is unavailable, continue independent work. Never silently replace a missing checkpoint with a random policy, treat a partial run as conclusive, or invent results. Identify a concrete blocker only after attempting a bounded recovery.

## 2. Locate, verify and reproduce the pilot

The starter bundle contains this prompt beside `PARALLAX/`. If given a separate `PARALLAX-Pilot-Kit.zip`, extract it into an empty directory and locate the inner `PARALLAX/`. Look for the directory containing `SOURCES.json`, `SHA256SUMS`, `pilot.py`, `challenge.py`, `bridge.py`, `twins.py` and both model subdirectories. Refer to this directory as PILOT below. Resolve paths relative to files or explicit configuration.

1. Read `README.md`, `SONAPSE-SUPERMIX-PARALLAX.md`, `SOURCES.json`, `portfolio.csv` and both MIT notices. Inspect actual code, especially `pilot.Overlap`, `pilot.donor`, `challenge.compatible`, `challenge.run`, `bridge.receiver`, `twins.make_pairs`, `ascent.policy.GRUAgent` and the two simulator interfaces.
2. Check the SHA-256 of `SHA256SUMS` against the value below. Verify all 33 listed files, including the four CSVs. Preserve original line endings and binary model files. Avoid Git line-ending conversion for the frozen fixture. Check object hashes in `SOURCES.json` and independently confirm both model files.
3. Use a virtual environment outside PILOT. Run the following from PILOT with that Python interpreter active. Use `PYTHONDONTWRITEBYTECODE=1` or the platform equivalent to keep the fixture clean. Capture a log outside PILOT and record the actual platform, interpreter, NumPy and BLAS versions.

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_research
python reproduce.py
```

Skip installation if the pinned dependency is already available. The archived environment was CPython 3.12.16 and NumPy 2.3.5. The expected reproduction is nine passing tests and four exactly matching episode CSVs. The two tests above overlap intentionally. Do not count them twice.

| Input | Expected identity |
|---|---|
| `SHA256SUMS` | `af1b37f317984d6c78f3da6c134574475c964047696dcfb1665e43e57e321531` |
| `apex/w4.apex` | 5,008 B · `73400418a90b136e552723104f1265dd8ade809c475faf9e8b8ffca26e88d224` |
| `ascent/core28_v1.pico` | 4,888 B · `89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453` |
| APEX upstream | [kai9987kai/SONAPSE-SUPERMIX-APEX](https://github.com/kai9987kai/SONAPSE-SUPERMIX-APEX/tree/9c710e9fd63c5dfece9331b2651b203eb7893839) |
| ASCENT upstream | [kai9987kai/SONAPSE-PICO-ASCENT](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/tree/81e0e51669c0667c80bf7016ff7dccf004269fb9) |

If a check fails, preserve the original, regenerate affected output in a fresh folder, compare the first differing field and trace the first differing observation, logit or action. Check dependency versions, floating-point tolerances and action order. Never modify expected digests to force a pass. Mark affected comparisons as unverified until resolved. With no pilot available, use the pinned upstream links for the exact licensed source subsets if accessible, implement geometry and interface tests independently and clearly identify missing evidence. The two upstream projects alone do not contain the PARALLAX pilot records.

## 3. Prior observations to reproduce

The following counts are exploratory references. Do not optimise to them. Treat all supplied maps, masks, trajectories, examples and post-hoc constructions as development material.

| Panel, each with 256 map pairs | Recipient strategy | Retained sensor | Replacement |
|---|---|---:|---:|
| Random, matched centre | Passive local | 148 | 153 |
| Random, matched centre | Local east then south | 165 | 172 |
| Random, matched centre | Trust the packet | 185 | 32 |
| Random, matched centre | Use then revoke | 185 | 146 |
| Random, matched centre | Wait for a check | 162 | 153 |
| Structured two-row | Local east then south | 167 | 170 |
| Structured two-row | Use then revoke | 176 | 129 |
| Structured two-row | Probe east and commit after agreement | 172 | 44 |

The initial passive message-only comparison was 152 versus 136 recipient wins. In the follow-up, the courier sent 233 complete packets and abstained 23 times. Legacy message methods used ordinary local learning on abstention, while the fixed baseline always probed. Keep this behaviour only for reproducing the pilot. Correct the mismatch for all new comparisons.

Replay `stress` case 26 and `twins` case 19 first. They are zero-based case IDs. Use the recorded pair identifiers and both sensor versions. Log a tick-by-tick explanation of why immediate use can win with a retained sensor and lose after replacement. The legacy CSVs mostly contain episode summaries. Regenerate the missing traces by instrumenting an external runner and compare terminal fields to the archived rows.

## 4. Enforce the information boundary

| Item | Contract |
|---|---|
| APEX source | Frozen 32-unit GRU. Call the public sensor, memory encoding, prediction and ranking routines. Preserve visit history and action masking. APEX may use executed motion. Indices 0–3 are north, east, south, west. |
| PICO recipient | Frozen 28-unit Core28. 55 float32 values. Indices 0–24 walls, 25–49 resources, 50–53 previous command one-hot, 54 pickup. Indices 0–3 for actions are north, south, west, east. A blocked command is still a command. |
| Shared sensor | North-up row-major 5×5 binary patch, centre index 12. One means impassable. Keep each environment’s native boundary handling. Initially corrupt the 25 walls alone. |
| Message | A single four-byte little-endian unsigned integer. Bits 0–24 are the inferred fixed inversion mask. Bit 25 marks a complete estimate. Bits 26–31 must be zero. Zero means abstention. A valid zero mask is `0x02000000`. |
| Execution | One donor deployment per group under a common sender policy. Send after its last normal observation, never an extra view. Count failed missions even if they produced a correct packet. Disconnect before target reset. |
| Audit | Record outcomes, real movement, true masks, event timing, seeds, map fingerprints and counterfactual labels outside the policy. Do not expose them through metadata, ordering, callbacks, global state or object references. |

Use an observation-only API. For example, the sender consumes `(walls25, executed_motion)` and returns a four-byte estimate at termination. The receiver exposes `reset(packet)` and `step(obs55) -> command`. It must run in a separate process or a replay harness receiving only those serialised values. Reject malformed lengths, reserved bits and invalid masks. Test the parser separately. In the deployed wrapper, record a malformed packet as invalid and use the same local fallback. Do not add a hidden freshness bit, donor score or age channel.

Use the original fixed east–south sender for the primary study. Implement the sender using only permitted observations. `pilot.donor` mixes simulation and correction in one function and may serve as a regression reference. Do not give its evaluator-only arguments to the deployed controller. Keep source and recipient model weights frozen and check hashes again at the end.

## 5. Build the smallest decisive experiment

### A. Geometry and evidence

Start with a static map, five fixed sensor-cell inversions and no other noise. Let `y[t,i]` be a wall reading and `m[i]` the persistent inversion bit. When a previous cell i and current cell j saw the same unchanged world position,

```text
y[t-1,i] XOR y[t,j] = m[i] XOR m[j]
m[12] = y[t,12]
```

The centre is occupied by the agent and must be free. For a move by `(dr,dc)`, current cell `(r,c)` corresponds to previous `(r+dr,c+dc)` wherever both indices are in the patch. Test the sign in all four directions. Do not wrap within the local patch.

Implement both an independent reference solver and a bounded version. The 5×5 grid has 20 horizontal and 20 vertical neighbour edges. Store seen, difference and conflict flags in fixed arrays or bitsets. One valid horizontal translation connects each row. One vertical translation connects each column. Together they identify every bit given the centre anchor. One axis alone leaves disconnected components. Propagate only justified bits. Retain contradiction counts and coverage by axis.

For PICO, under the static noiseless fixed-mask assumptions, a changed patch implies the preceding command moved the agent. An identical patch is ambiguous. Skip that comparison unless independent legal evidence resolves it. Never read the simulator’s collision flag. Under scene edits or delay the static inference can be wrong. Explicitly compare moved, blocked, sensor-change and world-edit explanations, limit the lifetime of old evidence and allow abstention. A resource on an allegedly blocked cell is a useful check only where the resource channel is reliable. Give all matched methods the same evidence.

Create two types of test pairs.

- **Equal observations, different movement.** In a clear patch invert the east sensor. In another world put real walls east and north and invert the north sensor. Keep other features identical and resources off screen. Command east then north. One agent moves twice, the other is blocked twice, yet the three PICO wall patches, command history and pickup bits agree. For an equally weighted pair no deterministic decoder can identify both exact masks from that transcript. State the limit narrowly. It is not a mission-success bound.
- **Undetectable change along one axis.** Choose five positions from two noncentral rows and complement the ten positions in those rows. Both masks have five inversions. Horizontal overlap differences agree even after replacement. Transpose for column pairs. Verify what an orthogonal move exposes. Do not assume complete input histories are identical simply because the overlap residuals match.

### B. Match the fallback and isolate memory

Build the full local baseline set before evaluating v1. Select one local policy L on validation using a rule specified in advance. Use the same L for every absent, malformed or immediately rejected hint. Verify identical commands, steps and terminal outcomes on those cases. If advice is rejected after movement, continue from the actual trajectory and remaining probe allowance. Never restart a mission or simulate a free retreat.

Run a 2×2 experiment before adding a learned selector. Use the same sender, masks, maps, acceptance rules, local estimator, fallback schedule and probe budget throughout. Isolate timing from memory.

| Arm | When advice becomes usable | State after a rejection |
|---|---|---|
| I1 | Immediately after the current consistency checks | One GRU retains its mixed history |
| I2 | Same checks as I1 | Switch to the separately maintained local history |
| D1 | After a compatible translated overlap | One GRU retains its mixed history |
| D2 | Same checks as D1 | Switch to the separately maintained local history |

Keep initial acceptance and revocation dependent on observation evidence alone for this factorial. Define the order precisely. At tick t read the unmodified observation, update evidence from the previous factual command and current observation, decide eligibility before any GRU consumes this frame, construct local and donor-corrected views, then advance each active state once. At reset both dual states start at zero. The donor branch may track its own corrected history before it is eligible to control movement. To isolate the effect of revocation from the effect of pre-activation history, use an exact copy of the local pre-inference state at the first delayed acceptance in the primary factorial. Evaluate continuous pre-activation as a separate ablation.

The single-state arm consumes only the selected view and retains its recurrent state through a switch. The dual-state arm always advances its independent local state on the locally interpreted view. Both views receive only the real previous command one-hot and pickup event. Selecting a branch must never advance that state a second time. Use separate writable hidden arrays, shared read-only weights and no shared previous-patch buffers that let correction overwrite raw evidence.

Record the first use, first incompatibility, first divergence from L, first full local identification, first action changed by the packet before identification, first post-rejection action difference and final outcome. Report I2−I1, D2−D1 and their interaction. Treat estimates restricted to rejected cases as diagnostics because rejection may itself depend on earlier decisions. If the second history never changes a decision, stop investing in more recurrent capacity and examine probe choice.

### C. Decide when movement is worth spending

Next build a deterministic two-history policy with a transparent decision log. Do not quietly add it to the factorial arms.

1. Route an absent or disproved hint to L. Prefer a complete, internally consistent local solution when its assumptions still hold. Record whether it disagrees with the hint.
2. On a valid unresolved comparison, obtain the local and corrected actions. If they agree, normally take that action. Log where both could be wrong for the same reason.
3. On disagreement, compare the two task actions with candidate movements that can distinguish hypotheses about a relevant exit. For each direction, estimate the chance of successful motion using only legal evidence, the number of outstanding disagreements that its overlap would resolve and the cost of moving away from the task. Make each term inspectable. Avoid treating a repeated horizontal observation as a test of a whole-row alternative.
4. Start with a simple rule that ranks an unobserved, discriminating axis ahead of repeating a tested axis, then favours the less obstructed direction and breaks ties using the local policy. Compare it with a rule that ignores the expected benefit of the answer. Freeze all thresholds on development data.
5. Keep separate counts for diagnostic decisions, actual command overrides, blocked moves, branch calls and passive observations. Grant each recipient at most two explicit diagnostic attempts, only at zero-based ticks 0–7. A probe consumes one allowance even on collision or when it happens to equal a task action. Do not hide planned probes as ordinary branch selection. The only legal non-probe actions are outputs from an eligible task policy or a predeclared matched fallback. Count fixed probe schedules by the same rule. The donor’s own two scheduled attempts are separate and charged to its mission.

A useful additional test is a pair of tasks with the same ambiguous readings but different relevant exits. If the suspected fault cannot change the next useful action, the agent should often continue without probing. Measure the cost of unnecessary checks and catastrophic missed checks. Do not reward the controller directly for detecting faults when this prevents it completing the mission.

### D. Learn the value of intervention only if there is headroom

Use development episodes to estimate the recoverable mistakes of the best rule. Fork the **training simulator only**, at decision points sampled without using future outcomes. Restore the full environment, policy states, evidence buffers, counters and random streams. Roll each legal first action to the horizon with the same specified continuation policy and matched exogenous events. Deduplicate identical candidate actions. Charge a probe and its movement cost to the appropriate branch.

Use the difference between eventual binary mission success after candidate a and continuing locally as the main training target. Negative values matter. Do not use privileged simulator features as selector inputs. Legal features may include per-axis overlap counts and residuals, evidence age, contradictions with resource observations, disagreement about neighbouring exits, logit margins, repeat-command counts, remaining steps and probe budget. Condition only on information available before the decision.

Compare a depth-three decision tree, a regularised linear or logistic model and a tiny quantised MLP if warranted. Specify the target and loss correctly, for example estimate two binary success probabilities and subtract them or regress the signed difference. Use group-level train/validation separation, frozen features, matched training budgets, at least five fixed training seeds for learnable methods and an explicit seed aggregation rule. Never select the luckiest seed. Include shuffled labels, a fixed prior and the same deterministic rule with equal compute access. Score the final quantised artifact in closed-loop runs on new trajectories.

If candidate actions offer little counterfactual headroom or the rule already dominates, quantify that finding. Skip unnecessary training and spend the remaining effort on verification, failure analysis and the smallest competitive implementation.

## 6. Baseline and attribution matrix

Run paired comparisons against the following. A baseline can win. Preserve legacy arms under distinct IDs.

| Control | Purpose |
|---|---|
| Clean sensor, uncorrected faults, local passive, fixed east–south | Reference performance and reproducibility |
| All eight ordered perpendicular direction pairs and a budgeted random probe | Detect a favourable direction or a lucky action schedule |
| Best local calibration with no communication, plus an equally funded local controller | Determine how much the packet itself adds |
| Always trust, immediate revocation, one checked movement, two-axis confirmation, explicit compatible-mask filtering | Test whether ordinary verification already solves the task |
| Empty, constant, shuffled and wrong equal-weight messages with independent sender assignment | Measure negative transfer and accidental information leakage |
| Switch inputs only, reset hidden state, two histories, replay the last four factual frames | Separate retained advice in memory from perception errors. Define the replay start state, use real commands and charge recomputation. |
| Conventional mapper, reactive controller and two-query deterministic rule | Test the necessity of recurrence and learned arbitration |
| True-mask reference, with no hidden state given to other arms | Estimate performance with perfect calibration. It is a privileged diagnostic. |
| Zero bytes, four bytes and a raw-transcript reference | Three binary patches and two 2-bit commands need 79 bits before any motion status or framing. Count every byte and match the observation horizon. A full-mission mask and a three-frame transcript use different evidence. |

Treat the always-wait-for-two-axes arm as a redundancy control in static conditions because the local solver can already identify a complete mask then. Include comparisons against c548, APEX’s column diagnostic, AION particle filtering and Prometheus visual odometry where licensed source and compatible inputs are available. Record their actual bytes and access to motion. Separate oversized, privileged or incompatible references from eligible competitors. Never imitate an upstream method approximately and label it an exact reproduction.

## 7. Define the experiment before opening a fresh test

### Split design and data generation

- Keep separate fixture, training, validation, locked test and later replication records. Use fixtures for regressions only. Reserve structural families and scarce sensor pairs before sampling ordinary masks. Build an exclusion set from `evidence/episodes.csv`, both masks in `stress`, the additional `bridge` alias and both masks in `twins`. Reconstruct the cases from inputs rather than mistaking row numbers for seeds.
- For five-bit masks over two of four noncentral rows, there are only 6 × 252 ÷ 2 = 756 unordered complement pairs before exclusions. A count on this kit gives 478 unused row pairs and 729 unused column pairs before enforcing no mask reuse. Recompute those checks. Lock unordered pairs and reversed duplicates together. Exclude shared masks across development and confirmation. Reserve a complete structural family or orientation for a genuine unseen test. Do not demand more independent devices than the generator permits.
- Hash full canonical layouts including dimensions, start, goals or resources and topology. Also retain upstream fingerprints. Reject duplicates between splits. For repeated sensor masks, aggregate map repeats within sensor clusters. Design arms with the same source, target, packet and exogenous events. Group related conditions and any repeated sensor identities before partitioning. The healthy all-zero mask is a fixed condition, with independent maps as units for a conditional clean claim.
- Expose the policy to no split identifier, trial number, fault category, true motion, impending change or future outcome. Keep source and target generators independent. Use separate deterministic streams for maps, faults, events, model training and bootstrap draws. Key external events by time and location so different action counts do not consume different noise schedules.
- Start with miniature fixtures, then profile 128 groups and run 512 newly generated development groups with a declared training and validation division. Reserve enough additional examples for training if justified. Report wall time, estimated complete-run cost and disk requirements. Keep all pilot and development evidence permanently separate from the locked outcome.

| Regime | Required challenge |
|---|---|
| Healthy | No faults on either side. Report an additional stale faulty message on a healthy target separately. |
| Persistent | Same fault on unrelated maps. Include unseen arrangements of the five inversions. |
| Random replacement | Different positions, equal fault count and matched centre bit. |
| Structured replacement | Complementary rows and columns, with a held-out orientation or shape and a direction-sensitive check. |
| Genuine scene change | Keep the sensor fixed, then change the world. Start with a scheduled opening of a wall, independent of the agent. Fix event timing and reachability before the run. |
| Outside model assumptions | Separately report delay, missing cells, intermittent flips, false walls and replacements mid-episode. Never feed an unknown bit into a binary solver as a known free cell. |

For door closures, define the occupied-cell rule and preserve reachability. The pilot simulator’s optional dynamic generator depends on the current agent position. For the primary matched experiment implement an exogenous event schedule in a separate wrapper. For effects that genuinely depend on actions, document the first divergence. Report rectangular and held-out maze topologies separately.

### Select and freeze

Select the strongest local strategy L and strongest eligible competing fixed or rule-based system B on validation. Include L in the eligible B set. Use equal-weight primary-stratum mission score, then fewer interventions, lower memory and stable method ID for tie breaking. Freeze one candidate C, its thresholds, weights, local fallback, donor, training seeds, eligible competitors, group structure, endpoints, stopping rule and scoring code before generating final cases. Compare the candidate with the strongest competing control even when it is inconvenient. If an existing baseline is the overall winner, say so.

Write a timestamped immutable protocol, code snapshot digest, generator digest, method identities and test seed commitment. Do not call an internal freeze an external preregistration. Estimate power on development data using observed paired discordance, cluster sizes and uncertainty in both directions. Begin planning at 2,048 paired map groups per primary regime. Simulate the probability of passing all required bounds under specified plausible effects, and report the effective number of independent sensor pairs. If the sample cannot justify a claim, state that it is underpowered. Additional maps cannot replace new sensor identities.

Implement a locked execution mode with atomic per-shard completion records. Check configuration hashes on resume. Do not expose running scores for adjustments. Finalise only after checking expected coverage, duplicates and failures. If an integrity bug contaminates the holdout, retain the failed run, document the cause and use a fresh, independently designated cohort for any corrected claim. Never retry the same test for a more favourable answer.

### Estimands and decision rules

For each group and arm let D and R be donor and recipient mission success, each 0 or 1. Define J = (D + R) / 2. Compute the paired differences on matched cases, then equal-weight the four primary regimes of persistent, random replacement, structured replacement and scene change. Define within-regime weights in advance so repeated masks cannot dominate. Report rates and differences in percentage points.

With the sender fixed, the difference in J is exactly half the difference in recipient success. A +3 point joint target requires +6 recipient points on average. A +7.81 point gain limited to one of four regimes contributes only about +0.98 joint points. Test this identity in code. Distinguish a useful narrow effect from the full target.

Use paired cluster resampling that preserves shared sensors, repeated maps and linked conditions. For inference over trained checkpoints, treat checkpoint identity as a separate crossed factor, or limit claims explicitly to the released checkpoint. Use a predeclared simultaneous one-sided 95% procedure across the following six lower bounds. A transparent default is Bonferroni at 0.05/6 with 50,000 paired resamples and fixed resampling seeds. Check coverage with synthetic null and sparse-discordance fixtures. For zero adverse events, include a conservative finite-sample bound at the independent-group level. Do not infer zero risk from a zero-width bootstrap. If exchangeability or sample support is insufficient, report the limitation and withhold promotion.

| Test | Required outcome |
|---|---|
| 1 · Transfer | C minus L on persistent recipient success ≥ +5 points, lower bound above zero. |
| 2 · Joint improvement | C minus B on the primary joint score ≥ +3 points, lower bound above zero. |
| 3 · Healthy input | C minus L on recipient success, lower bound above −1 point. |
| 4 · Random replacement | Same recipient comparison, lower bound above −2 points. |
| 5 · Structured replacement | Same recipient comparison, lower bound above −2 points. |
| 6 · Scene change | Same recipient comparison, lower bound above −2 points. |

Count every failed mission and abstention. Abstention from advice still requires navigating. Keep engineering failures separate and account for them explicitly. Report numerator, denominator, paired wins, ties, losses, absolute difference, adjusted bounds and all regressions. Decompose net gains into wins rescued and prior wins lost. Include a sensitivity analysis over sensor retention and source reuse for 1, 2, 4 and 8 recipients. A mixture projection is not a newly observed result.

Only a candidate passing all six criteria, the resource requirements and integrity checks qualifies as a **candidate within this benchmark**. Attribute improvement to learning only if a separately specified comparison beats the deterministic equivalent at matched information and compute. A further architecture claim needs independent replication, multiple checkpoints, reverse transfer and a second domain. A failure to establish non-inferiority is inconclusive about safety and must be reported as such.

## 8. Build an implementation another researcher can run

Use the following proposed structure under `v1/`. Adapt it to the project if useful. Keep a documented entry point for each operation.

| Path | Responsibility |
|---|---|
| `parallax/adapters.py` | Read-only upstream wrappers, direction conversions and frozen-weight checks |
| `parallax/evidence.py` and `packet.py` | Reference geometry, bounded evidence, parser and compatibility checks |
| `parallax/memory.py` and `selector.py` | Factorial, two-state policy, explicit rule and optional learned selector |
| `parallax/worlds.py` and `protocol.py` | Independent generators, partition manifests, protocol freeze and cost enforcement |
| `parallax/runner.py` and `training.py` | Deterministic episodes, resumable jobs and development-only counterfactual training |
| `parallax/audit.py` and `statistics.py` | Independent scoring, paired estimates and integrity checks |
| `native/` | C99 reference, tests, memory and latency measurements |
| `tests/` and `configs/` | Regression fixtures, split tests, smoke and locked recipes |
| `reports/`, `runs/` and `studio/` | Evidence, verdicts, compact traces and an offline viewer |

Provide a CLI compatible with the following operations and document exact Windows PowerShell and Linux/macOS commands. These are implementation targets, not existing commands in the pilot. Do not leave empty subcommands.

```sh
python -m parallax doctor --pilot ../PARALLAX
python -m unittest discover -s tests -v
python -m parallax replay --panel stress --case 26 --both
python -m parallax replay --panel twins --case 19 --both
python -m parallax run --profile smoke
python -m parallax run --profile development --groups 512
python -m parallax analyse --profile development
python -m parallax freeze --config configs/confirm.json
python -m parallax run --profile confirm --frozen --resume
python -m parallax audit --profile confirm
python -m parallax report --profile confirm
python -m parallax export --format c99
```

Store machine-readable run manifests with schema version, source and model hashes, parameters, settings, command, environment, start/end times, counts, stream identities, cost totals and any exceptions. Write one compact row per group × condition × method × checkpoint. Keep the audit-only truth separate from the controller trace. Reconstruct full traces from seeds for selected cases and all first failures. Ensure a separate scorer can recompute the outcome tables and all six tests from raw records without importing the selector. Test the audit by deliberately damaging a copied record, omitting a method and duplicating a case.

### Native deployment and portability

- Deliver a bounded C99 implementation of the packet, evidence updates and selected controller logic. Reuse compatible upstream kernels only after checking versions, licences and trace parity. Expose init, reset, step and state-copy operations. Keep per-agent memory isolated. Avoid unbounded history and allocation inside the inference loop.
- Target four message bytes, ≤1,024 additional mutable bytes including the second state, buffers and extra workspace, ≤1,024 extra bytes of learned weights or lookup tables and ≤2 Core28 forwards per live decision on the candidate path. One extra float32 GRU state is 28 × 4 = 112 bytes. Count shared weights once and disclose both packed and expanded runtime costs. Count replay and every scoring call even when its output is discarded.
- Measure the complete deployed footprint. Report static state, stack, heap, workspace, code, optional tables and model storage separately. Compare paired median and p95 latency on the same CPU. Use a clearly identified warm-up and sample count. Python object sizes and file size alone do not certify embedded memory.
- Test against Python on fixed input traces and full episodes. Require exact packet bytes, decisions, actions and terminal outcomes. Declare numerical state tolerances before testing, report maximum errors and save the first mismatch. Test reset and snapshot restoration. C99 builds should use strict warnings. Run sanitiser checks where supported. Never report parity for a runtime you did not execute.

### Offline evidence viewer

Keep `PARALLAX/explore.html` unchanged. Build a new self-contained `v1/studio/index.html` from actual records, with embedded CSS, JavaScript and a compact sample. Support local file opening without a server or CDN. Include a matched map comparison, a 5×5 sensor diagram, the proposed actions under both memories, the selected move and reason, budgets, advice status, first divergent tick and a clear distinction between observed scores and projections. Let a user jump to a rescued case, a regression and a tie. Separate audit-only truth visually from what the agent could observe.

Provide keyboard navigation, legible text, high-contrast indicators, reduced-motion support, descriptive alternatives and mobile layouts. Verify controls and record which browsers were actually tested. If an experiment is unavailable show its status. Never fill a graph with dummy results.

## 9. Required validation

1. Verify the frozen inputs before and after the campaign. Rerun the pilot suite. Confirm that the old viewer and scripts remain usable.
2. Test every direction conversion, all-clear versus absent packets, high bits, invalid sizes, centre inversions and contradictory observations. Enumerate all 512 masks on a reduced 3×3 fixture and test randomized 5×5 worlds. An independent checker must agree where a complete solution is justified.
3. Demonstrate the equal-observation motion example, row and column ambiguity, constant views, blocked commands, missing data, sensor changes, edited walls and contradictions arriving after a complete solution. Never trust a mask forever merely because it was once consistent.
4. Verify noninterference. The same legal packet and observation prefix must produce identical decisions under altered hidden truth, trial metadata and future suffixes. Test that no donor data except the packet reaches the receiver. Check the local and donor state arrays for aliasing. Recompute the local state by replaying the factual prefix through a fresh frozen instance.
5. Verify action and call budgets with a guard outside the selector. Test attempted overrun, final-step probes, collision handling, null-message fallback identity, simultaneous acceptance and contradiction, and repeated resets.
6. Confirm identical case-level results for single-worker and sharded runs excluding timing metadata. Interrupt a test job, resume it, and prove that no group was lost or counted twice.
7. Test split isolation, reversed mask duplicates, warm-start contamination and ineligible test-time labels. Check each reported effect against hand-calculated tiny fixtures including all ties, perfect improvement and deliberate harm.
8. Validate the native trace and the offline viewer separately. Rebuild the release in a clean folder, run its documented first command and compare evidence hashes.

## 10. Research lineage and next experiments

Read the portfolio inventory and the prior plan in the kit. Refer to the following sources when their interfaces matter. Pin and attribute any code or data actually reused. Keep this work focused.

- [COUNTERPOINT](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT) and [CROSSWIRE](https://github.com/kai9987kai/CROSSWIRE) inform the paired tests, information budgets and multiple compatible interpretations.
- [SUPERMIX-central](https://github.com/kai9987kai/SUPERMIX-central), [Tether](https://github.com/kai9987kai/Supermix-Tether) and [FAULTLINE](https://github.com/kai9987kai/FAULTLINE) motivate actual acquisition costs and correlated-failure tests.
- [GEOMETRIA](https://github.com/kai9987kai/SONAPSE-SUPERMIX-GEOMETRIA), [TRANSFER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER) and [WAYFINDER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-WAYFINDER) motivate mean-state, mapper and simple-rule controls.
- [PICO C99](https://github.com/kai9987kai/sonapse-pico-c99), [PICO Studio](https://github.com/kai9987kai/SONAPSE-PICO-STUDIO), [RELAY](https://github.com/kai9987kai/SUPERMIZ-SONAPSE-RELAY) and [Pipeline](https://github.com/kai9987kai/SONAPSE-SUPERMIX-Pipeline) inform portability, restore and evidence conventions.

Before making a novelty claim, check current primary research against the earlier bibliography. Distinguish motion-based detector calibration, active sensing, robustness training, frozen-policy repair and transferable decision rules. Record what a close competitor already does and what experimental difference remains. If sources cannot be checked, leave novelty unresolved.

After the primary result, attempt the reverse handoff with the correct motion restrictions, then test the same decision features on [AXIOM’s camera exchange problem](https://github.com/kai9987kai/SONAPSE-AXIOM/blob/main/docs/GATE.md). Include a zero-information twin, exact assignment baseline and separately labelled paid observation. Compare a frozen selector with refitting. If the latter alone works, describe architecture reuse. A different environment with the same sensor interface is insufficient evidence for general cross-domain transfer.

## 11. Delivery and completion

Execute in this order. Reproduce the pilot, implement regression traces and the matched factorial, run the deterministic comparisons, measure headroom, train only justified alternatives, freeze the protocol, evaluate, audit, port and package. Keep independent engineering work moving when a longer campaign is blocked. Do not spend the first session on UI polish.

Before finishing, deliver a working `v1/` tree, `README.md`, `STATUS.md`, `PROTOCOL.md`, `VERDICT.md`, `NEGATIVE_RESULTS.md`, a concise research report, dependency pins, upstream notices, source manifest, machine-readable evidence, tests, replay examples, native measurements, offline viewer and a checksummed release archive. Exclude virtual environments, machine-specific secrets and large temporary files. If a native port, training stage or confirmation is incomplete, mark it explicitly and give the last verified command and precise resume command. Do not hide a failed gate by renaming the experiment.

Lead the final answer with the result and the strongest comparator. Include what actually ran, exact counts and adjusted bounds, gains and regressions by condition, measured resource use, a useful failure case, links to the runnable files and what remains unresolved. Distinguish internal reruns from independent replications.

**Begin now.** Locate PILOT, verify the inputs, run the reproduction and instrument both named cases. Proceed directly to the matched four-arm experiment. Success means finding out which mechanism earns its cost, even when a simple local rule wins.

