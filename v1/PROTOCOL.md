# PARALLAX v1 protocol

This is a reading guide to the [internal freeze](runs/freeze/protocol.json) at **2026-12-21 13:03:29 UTC**. The machine-readable configuration, source snapshot and commitments were saved before test generation. This guide and the secondary analyses were written later. There was no public preregistration.

| Item | SHA-256 |
|---|---|
| Canonical protocol body | 348c46129174a52f266da918e1d50db5d66addf21f2063caf95492d46d8699a1 |
| File-to-digest map | a0beaac7540ac133bfc895b9aae20cbd83e653de13c95b333e257b50a08dff02 |
| [Archived source](runs/freeze/source-a0beaac7540ac133bfc895b9aae20cbd83e653de13c95b333e257b50a08dff02.zip) | e4a66395d98a0a516b4dca3e9b42b989ae1c5df0a481e43456c85b964aa8c397 |
| Sensor and case partition code | db89ca2a3da12621f3c0a5586007bfcf4d5ac99221f0600aa6f900053cab7dfc |
| World generation code | ec2818a1eb1ad4a0f5e49ee5102e92dba4dc7245c56b2a6ede2b4be2f45e28a1 |
| Seed, source map digest and design commitment | a12e95968117ce846e7379fe9e8f51585e23f7231a94fea31dde2928dafbaf45 |

The [file checksum](runs/freeze/protocol.sha256) also covers the stored digest field and pretty printing. Use a JSON reader that handles arbitrary-size integers. The test seed 2261673779871125216 exceeds JavaScript's safe integer range. It was committed with the code and design. The repetition seed is 94175813. Each has separate source, recipient, sensor, event and assignment namespaces. The generator rejects complete layout collisions and retired sensor pairs.

## Question and estimands

Can frozen Core28 exploit one 4-byte calibration from frozen W4 on an unrelated map, without sacrificing missions when that calibration becomes stale? APEX must collect and return. PICO must collect all five items within 60 moves. Success is binary. Count failed sources and abstentions. One source deployment is shared over its related conditions and arms. A no-communication receiver is still charged that same donor for the joint comparison.

For each matched group let D be donor success, R receiver success and J = (D + R) / 2. First average map repeats within each device, then devices within a regime, then give retained, random, structured and scene regimes exactly one quarter each. Identical numbers of repeats make the map-level mean agree with the device-weighted estimate. A fixed sender cancels out of every difference. A three-point mean J gain needs six points of mean R gain. A 7.81-point benefit confined to one stratum contributes 0.97625 points to J.

## Split and stopping rules

| Partition | Donor groups | Distinct units and roles |
|---|---:|---|
| Archived pilot | Four 256-row panels | Reproduction and named replays only. Related stress and bridge cases are never treated as independent holdouts. |
| Smoke | 8 | Interface and sharding tests with one worker. |
| Profile | 128 | Cost sizing with one worker. |
| Development | 512 | 256 ordinary, 128 row devices, 128 healthy. Within each family, every fourth index goes to validation. There are 384 training and 128 validation groups. |
| Confirmation | 14,336 | 4,096 ordinary devices, 4,096 independent healthy maps and 768 structured pairs on eight maps each. Columns and the maze generator first enter here. |
| Internal replication | 1,536 | 512 ordinary, 512 healthy and 128 structured pairs on four maps each. Same two checkpoints. Seven methods. No pooling. |

For a noncentral row pair there are six choices of rows, 252 five-cell subsets and two orientations per unordered pair. That gives 756 pairs. The [pilot reconstruction](runs/fixtures.json) excludes 1,533 distinct masks and 1,536 layout hashes. After these exclusions 478 row and 729 column pairs remain before enforcing disjointness. Reserve structures before ordinary faults. Retire both members, including reversed orientations. No ordinary draw is a member of the structured pool. The healthy zero word is a fixed condition, with maps as independent units for a conditional healthy claim.

Confirmation uses 256 row and 512 column identities, each repeated eight times, including one maze. The resulting 6,144 structured cases have **768 independent device pairs**. Replication uses 32 row and 96 column pairs, each repeated four times, including one maze. Ordinary and healthy sets are one quarter maze. Rectangular PICO layouts come from the supplied generator. Mazes use depth-first passages on a 13×13 grid with seeded extra links. All resources must be reachable at reset. Layout hashes include shape, walls, initial location, task locations and topology, alongside upstream fingerprints.

Ordinary devices share their source, target and base mask across retained, random replacement, real scene edit and stale-message-on-healthy comparisons. Replacement preserves the centre bit and five inversions. A nearest interior wall opens just before the observation at a predetermined tick 2 through 5. It cannot close on the agent or destroy reachability. Visibility depends on the actual path. One quarter of ordinary groups also receive five separate challenges. These involve one-tick wall delay, 10% erasures, 5% transient flips, 8% forced walls, or a switch at tick 8. Key transient draws by sensor cell and tick. No condition label reaches a policy.

The [locked roster](configs/confirm.json) gives 31,744 recipient conditions × 20 arms = 634,880 confirmation episodes. Replication has 3,712 conditions × 7 arms = 25,984 episodes. Exactly one row per group, condition, method and released receiver checkpoint. No interim outcome reports, replacement draws or stopping on a favorable score. Shards have a configuration digest, gzip payload, count and atomic completion marker. A stage seal hashes the markers. Complete coverage, declared method sets, inputs, donor assignments and independent physical outcome reconstruction are required before scoring. Damage stops the audit. An invalidated claim would need a separately designated cohort.

## Observation contract

- W4 has 32 recurrent units. Its public occupancy, beacon and **executed** motion feed the original memory, prediction and ranking functions. Commands are N, E, S, W. Execute east then south at source ticks 0 and 1, debit both, record overrides, apply a complete estimate locally and send only after the last normal observation. There is no terminal glimpse.
- The receiver gets only four bytes at reset and 55 little-endian float32 values per step. They encode 25 walls, 25 resource bits, four previous-command indicators and one pickup. PICO uses N, S, W, E. Even a blocked attempt becomes a previous command. No collision flag is passed. The replay harness copies the serialized input. Metadata, masks, labels, positions and event schedules remain evaluator-side.
- The little-endian word has 25 row-major inversion bits and completeness bit 25. Bits 26–31 must be clear. Hex 00000000 means absent. The numeric word 0x02000000 is a valid all-clear mask and appears as 00 00 00 02 on the wire. Invalid lengths, missing flags on nonzero words and reserved bits produce an invalid status and exact fallback.
- The separate transcript carries three 25-bit views, two 2-bit commands and two motion flags, 81 bits in 11 bytes with seven zero pad bits. Its decoder has the same horizon as short_mask. A full-episode four-byte message can use later evidence. The diagnostic true-mask arm receives the true initial mask and a second four-byte update only for the mid-mission switch.

## Evidence and intervention

Under a static binary view the occupied centre is free. A translated overlap constrains the XOR of the masks at each pair of readings. Current (r,c) matches previous (r+dr,c+dc) within the patch. A single horizontal translation connects each row. A single vertical translation connects each column. Together and with the centre anchor they identify all bits. One direction alone leaves unanchored components. The bounded solver stores two 20-edge sets, difference and conflict bits, counts and ages. A separate graph solver checks the static construction.

For PICO, changed readings are treated as evidence of movement under this model. Identical readings do not establish a collision. The agent skips that comparison. A missing wall breaks the chain. Unknown values are represented by −1 at input and a neutral 0.5 for the neural view, never by a verified free bit in the binary solver. Evidence more than 16 steps old on an axis expires. A centre change, contradictory cycle or impossible resource restarts the estimate. Residuals against stationary and translated explanations can suggest an edit. This remains a heuristic, particularly under delay. Resource occupancy is reliable throughout the present study.

Two limitations are constructive. The [equal-observation fixture](parallax/reference.py) has identical three-frame histories under different masks even though two commands move in one world and collide in the other. A deterministic decoder cannot recover both exact masks on that balanced pair. This places no universal bound on mission success. Flipping two whole noncentral rows leaves horizontal differences invariant. A vertical move exposes boundary edges. The transpose reverses those roles. Matching residuals alone imply no equality of full observations.

### Local choice and timing

The [selection design](reports/selection-design.json) predates development. Score validation recipients by equal primary-regime weights. Prefer fewer probes, a smaller estimated state, then a stable method ID. Eligible fixed local and communication methods include L. Exclude oversized references, privileged information, diagnostic message assignments and recomputation beyond budget. Treat a tie between the local mapper and a mapper with checks as an estimated-state tiebreak. The checked map carries an additional word and flags. The +8 B bookkeeping correction preceded confirmation and is distinct from compiler measurements.

**L = B = mapper.** It enumerates compatible healthy-or-five masks when one axis is known, retaining only justified common flips. A 15×15 sliding map integrates corrected observations, estimates movement from the raw evidence and runs a breadth-first search for resources, then frontiers. **C = benefit.** While a valid unresolved word is active, independent GRU histories propose local and corrected actions. A shadow of L follows factual commands, ready for abstention, rejection or complete local identification.

Read the unmodified observation, update evidence from the previous factual command, reject incompatible advice, decide eligibility, construct views, then advance active histories once. I1 and I2 act immediately. D1 and D2 wait for a compatible translated overlap. Single-state arms retain mixed inputs after acceptance. In dual-state arms the local GRU advances on every factual frame. The delayed second state copies the local pre-inference state at first acceptance. Continuous pre-activation is separate. Rejection at the same tick as eligibility takes precedence. After actual advice use, factorial arms resume the local-input GRU so the difference between mixed and factual hidden states can affect decisions. An earlier development screen returned both cases to the mapper and masked that difference. Those results remain under the mapped_ prefix. See the [pre-freeze correction](configs/mechanism.json).

For C, agreement moves normally. On disagreement, rank tests by informative residual, unseen axis, traversal weight, local preference, lower cost and direction. Compare advice with the anchored local bits. Count adjacent disputed exits involved in the two proposals. On an unseen axis, gain is four times the number of discriminating relevant exits plus up to three distinct boundary differences. The traversal weight is 10, 50 or 90 for zero, one or two open views, or 100 for a reliable resource. Costs are 0 for local, 1 for the corrected proposal and 2 otherwise, with two more for leaving a local pickup. Charge a diagnostic when a relevant check scores at least 35 from weight × gain − 70 × cost. Otherwise select the corrected proposal with unresolved information, else local. The weights are heuristics. Unknown bits have a zero representative when calculating boundary differences. This can misrank competing orientations.

Each recipient has at most two diagnostics in ticks 0–7, charged even on collision or when the same action is already a task proposal. An external guard counts calls, overrides and attempts. A proposed action and a diagnostic debit are separate decisions. An override compares the actual command with the logged base action. A difference from the no-message trajectory is logged separately. Every used probe permanently consumes time and allowance.

### Training and matched alternatives

See [development results](reports/development.csv) and [attribution](reports/attribution.json). The suite includes all eight ordered perpendicular pairs, a deterministic observation-hash random pair, passive, active, consistent-mask, equally funded two-local-GRU, reactive, mapper and c548 controls. Other comparisons include one and two axes, trust, reset, four-frame replay from a zero state, continuous pre-activation, map correction, agreement, benefit-blind and task-first rules, wrong, constant, shuffled and empty messages, true and clean references. Four-frame replay uses actual prior observations and commands. Recomputed calls count toward cost. Because the first two calls on a tick have separate fields, total replay work is total calls minus steps for this single-state arm. AION and Prometheus are validation-only oversized references. The APEX column routine is evaluated on APEX with its permitted motion.

Training forks use the first unresolved disagreement in the allowed window, independent of future outcomes. Restore environment, policy histories, evidence, repeat counts, remaining probes and exogenous events. Roll four distinct first commands under the same continuation. When a rule charges a diagnostic for a task action, also replay that exact debit to reproduce it. The label is binary success after the action minus success after the local proposal. All training labels remain within 384 development training groups. The [headroom check](reports/headroom.json) exceeded the two-point prerequisite. There were 162 eligible decisions in 89 groups, 648 signed targets.

Fit the [20 legal fields](reports/training.json) with a depth-three tree, regularized linear regression and a six-unit ReLU MLP. Use five group bootstrap seeds 167, 271, 379, 487 and 593. Average linear coefficients before rounding, and average five quantized tree or network predictions. Compare shuffled labels and a zero prior. The exported integer artifacts control new trajectories in closed loop. The learned challenger must improve on the best eligible rule by at least one validation point. None did. No seed is selected by outcome.

## Decision rule

The [development simulations](reports/power.json) start at 2,048 cases per main condition. They use observed paired discordance, smoothing, partially pooled correlations for linked conditions, 30,000 normal draws and varying within-device correlation. With the adopted counts and assumed correlation 0.25, all six conditions passed together in 34.99% of simulations at the two point targets, in 97.45% under the specified broad improvement, and in none under the observed development effects. Power is poor near the thresholds. Under a neutral structured effect its own margin passed about 80.42% of the time at 0.25 correlation and 31.25% with perfectly correlated repeats. This planning approximation does not model every finite-sample guard. Repeated maps cannot supply new independent sensors.

After the independent physics audit, estimate six simultaneous lower bounds from 50,000 paired cluster draws with the recorded seeds. Each ordinary draw carries its linked retained, random and scene results. Each structured draw carries the entire within-device mean. Resample within the original ordinary and healthy topology strata and within the original structured orientation strata. The joint vector histogram permits exact empirical bootstrap sampling via multinomial counts. Use the lower order statistic for one-sided tail probability 0.05/6.

When either sign has fewer than 12 independent nonzero clusters in a supporting family, also bound the mean gain and mean loss separately by inverting a Chernoff inequality for bounded independent observations. Divide the tail budget over both signs and contributing families. Use the smaller of the resulting lower bound and the bootstrap lower bound. With zero adverse clusters the additional individual adverse-risk limit uses 1 − α^(1/n), with the family allocation of α. Zero observed harm does not imply zero risk.

| Comparison | Point estimate in pp | Adjusted lower bound in pp |
|---|---:|---:|
| Retained R, C − L | ≥ +5 | > 0 |
| Primary J, C − B | ≥ +3 | > 0 |
| Healthy R, C − L | — | > −1 |
| Random replacement R, C − L | — | > −2 |
| Structured R, C − L | — | > −2 |
| Scene change R, C − L | — | > −2 |

A benchmark candidate must meet **all** six tests plus the integrity, resource and parity requirements. Failure of a non-inferiority bound leaves safety unresolved. A gain cannot be credited to learning without beating the deterministic equivalent under matched information and compute. A new checkpoint or external replication would be a different inferential unit.

The original synthetic checks tested six contrasts across 1,000 panels. Coverage was 95.0% at 20% discordance and 100% at 0.9% or zero discordance. The later [linked synthetic checks](reports/coverage-linked.json) also exercise repeated structures and shared ordinary outcomes. They are diagnostics of the procedure under specified sampling laws. The independent [standalone scorer](tools/independent_score.py) reads the compact raw records without importing any study module. Its output is checked against the registered scorer.

## Engineering and exploratory work outside the freeze

The primary implementation and all model files stay sealed. C99, the second scorer, the viewer, synthetic checks and the three studies below are separately versioned. Their results cannot change the method, scoring, test cohort or verdict.

- [Message control plan](supplement/message-plan.json) repeats matched negative and equal-horizon controls on the internal replication sample. The same controller sees the real packet or each intervention. Results are descriptive and share the underlying sample.
- [Reverse plan](supplement/reverse-plan.json) sends PICO's observation-only estimate after the last normal frame. APEX receives native occupancy, beacon and executed motion. Its two branches share the same factual visit history, and its probe ranking has no resource-location bits. The separate APEX column baseline requires odometry. Fresh masks and layouts are retired from the frozen cohorts.
- [AXIOM plan](supplement/exchange-plan.json) uses archived camera and speech streams, a strict two-order rule, explicit enumeration of camera permutations, and paired mirrors. The purchased feature is unavailable to free policies. See [the cross-domain methods](reports/EXCHANGE_METHODS.md).

The mixture table is a scenario calculation. For each sensor condition and reuse count k, compute (mean D + k × mean R)/(1 + k). Interpolate retained and replacement components at the stated retention fraction. Rates are held fixed. These projections are neither importance-weighted trials nor new multi-recipient observations.
