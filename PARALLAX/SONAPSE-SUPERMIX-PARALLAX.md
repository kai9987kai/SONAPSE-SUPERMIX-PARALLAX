# SONAPSE × SUPERMIX PARALLAX

**Can one small agent teach another when to trust its sensors?**  
Research plan and implementation brief · Kai Piper’s SONAPSE / SUPERMIX programme · 21 December 2026

## The decision

Build a small controller that takes advice from another agent, tests that advice by moving, and discards it before a bad correction ruins the task.

An APEX courier crosses a map, finds a resource and returns home. On the way it can learn which of 25 wall readings are inverted. It sends a four-byte calibration and disconnects. PICO starts on another map to collect five resources. Sometimes the sensor has been replaced. PICO has to decide whether to use the correction, test it or work alone. Each diagnostic move comes out of the normal mission budget.

**There is already a result to build on.** In a follow-up on 256 simulated map pairs, PICO won 185 missions using advice with a revocation rule and 165 using a strong local check when the fault persisted. When the fault changed, that comparison reversed to 146 against 172. The research goal is to keep the first advantage while eliminating the second loss. No method tested has earned a breakthrough claim.

**The proposed idea** is to keep separate memories for the two explanations. If both suggest the same move, take it. If the actions disagree, spend a move only when its outcome can tell the explanations apart and the answer affects the mission. The pilot below tests simpler rules. Sections 3–6 specify the new work.

## 1. What ran

The experiment used two released INT4 controllers, their own repository environments and their NumPy inference code. The model hashes and Git source blobs were checked. Neither model was retrained. The pilot kit includes both models, licences, checksums, episode records, scripts and an offline results viewer.

| | APEX Courier | SONAPSE-PICO-ASCENT Core28 |
|---|---|---|
| Mission | Complete a round trip and diagnose the sensor | Collect all five resources in 60 steps |
| Model file | 5,008 bytes, GRU with 32 hidden units | 4,888 bytes, GRU with 28 hidden units |
| Inputs | 37 values including executed movement and goal bearing | 55 values including previous command, resource grid and pickup |
| Common channel | North-up, row-major 5×5 occupancy | Same convention, different boundary handling |
| Source | [APEX 9c710e9](https://github.com/kai9987kai/SONAPSE-SUPERMIX-APEX/tree/9c710e9fd63c5dfece9331b2651b203eb7893839) | [ASCENT 81e0e51](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/tree/81e0e51669c0667c80bf7016ff7dccf004269fb9) |

The sensor inverts five fixed positions in the wall patch. They move with the sensor. The world stays still. Resources, bearings and action feedback are intact. No maps, model weights, hidden states, labels or seeds cross the message channel. A failed courier may still send a valid correction. Its mission failure counts.

### First screen · 256 source and recipient pairs

| Strategy | Courier wins | Corrections sent | PICO wins | Total wins / 512 |
|---|---:|---:|---:|---:|
| Courier calibrates while navigating, PICO works alone | 166 | 0 shared | 136 | 302 |
| Send what normal navigation discovered | 166 | 179 | 152 | 318 |
| Try the missing axis at decisions 3 and 4 | 184 | 198 | 158 | 342 |
| Always command east then south at the start | **199** | **221** | **162** | **361** |

PICO without repair won 28/256. A clean sensor gave 167/256. The fixed two-command start won this screen. The courier continued learning until its mission ended, so 221 sent corrections do not mean 221 masks recovered in two moves.

The clearest message-only comparison keeps the same passive donor and the same local fallback. Sending what it discovered gained 31 wins and lost 15, a net **+6.25 percentage points** with a descriptive 95% paired bootstrap interval of +1.17 to +11.33. This supports sharing when the fault stays the same.

### Follow-up · 256 new map pairs, two sensor conditions per pair

The courier tried east then south. It won 215 missions and sent 233 complete corrections. In the replacement condition the fault still inverted five cells and retained the centre bit. A centre-only test could not detect the swap.

| PICO rule | Same sensor | Replaced sensor |
|---|---:|---:|
| Learn during ordinary movement | 148/256 | 153/256 |
| Local east then south, no message | 165/256 (64.5%) | **172/256 (67.2%)** |
| Trust a received correction | **185/256 (72.3%)** | 32/256 (12.5%) |
| Apply immediately, revoke on contradiction | **185/256 (72.3%)** | 146/256 (57.0%) |
| Wait for one consistent translation, continue checking | 162/256 (63.3%) | 153/256 (59.8%) |

Against local east–south, immediate use with revocation gained 38 and lost 18 on the same sensor, **+7.81 points** [2.34, 13.67]. After replacement it gained 16 and lost 42, **−10.16 points** [−15.63, −4.69]. These are system comparisons. Without a message, the advice arms fall back to ordinary local learning. The two-move control still probes. The next trial must match fallback actions.

If those rates held, revocation would break even against the two-move rule when **56.5% of sensors retain their fault**, from 20p − 26(1 − p) = 0. This is a projection from these samples. In a 50/50 mix, revocation trails by six wins across 512 condition outcomes.

**Open case 26 in the viewer.** The courier failed its mission yet delivered a correct calibration. PICO succeeded using that advice and failed with the local check. Swap the sensor on the same map and those outcomes reverse. Immediate use never triggered a rejection in the replacement run. An agent’s first choices can prevent it from seeing evidence that would change its mind.

### A harder test · 256 additional pairs

Sideways movement compares cells along rows. If the new fault differs by flipping two whole rows, horizontal comparisons still agree. I constructed faults with five inverted cells within two noncentral rows, then complemented both rows. The old and new masks have five inversions each and agree at the centre.

| Recipient method | Original sensor | Two-row replacement |
|---|---:|---:|
| Local east–south | 167 | **170** |
| Immediate trust | **176** | 13 |
| Immediate use with revocation | **176** | 129 |
| Wait for a compatible translation, keep checking | 169 | 142 |
| Probe east, accept on agreement, otherwise finish the local check | 172 | **44** |

The last rule accepted the packet in exactly the same 189 cases in both conditions. Its one horizontal check cannot detect this change. A vertical movement, a visible resource or knowledge of map statistics may help. This deliberately difficult test followed the `bridge` analysis, which reused the previous maps and changed the fault count by toggling one row.

**Evidence boundary.** These are CPU simulations with one checkpoint per task, static maps and persistent inversions. The three panels cover 768 different map pairs. Three donor masks recur between the first two panels. The two-row panel excludes earlier masks. All these cases are now development data. The 95% intervals use 10,000 paired case resamples conditional on the checkpoints. There was no preregistration or adjustment for method selection in this exploration. Nine tests passed and a second execution reproduced four CSV files byte for byte. This checks repeatability on one machine. Independent replication remains open.

## 2. Why the four-byte message works

If sensor cells i and j see the same unchanged world position in successive views, their two readings differ precisely when their fault bits differ.

**observedᵢ ⊕ observedⱼ = faultᵢ ⊕ faultⱼ**

Here ⊕ means that two bits differ. Connect sensor positions with those measured differences. The centre must be free because the agent occupies it, so the centre reading fixes its fault bit. Propagate differences from that anchor.

- A successful one-cell horizontal translation links each row. A vertical translation links each column. Together they connect the grid and determine the full mask under the stated assumptions. They need not be consecutive.
- APEX observes actual motion. PICO receives only the command. A changed wall patch proves movement in this static deterministic setting. A repeated patch might indicate a collision or a successful move with an identical view. The pilot skips that comparison. Moving walls, flicker and delay break this reasoning.
- A little-endian 32-bit word carries bits 0–24 for the correction and bit 25 for completeness. Bits 26–31 are zero. An all-zero word means abstention. Four bytes measure communication only. The model, inference, graph and working memory have separate costs.

One test demonstrates a hard limit. World A is clear with a faulty east reading. World B has real walls to the east and north with a faulty north reading. With no resources visible, east then north moves twice in A and is blocked twice in B. All three observed wall patches and PICO’s command and pickup history match. Exact fault identification from this balanced pair alone cannot exceed 50%. APEX’s motion feedback breaks the ambiguity. The bound applies only to that transcript. Other movements or the task itself may be easier.

## 3. The research programme

### Primary hypothesis

A compact controller that keeps a local interpretation and a donor-corrected interpretation alive at the same time can preserve an advantage when advice is valid, without paying the large penalty seen when advice becomes stale. The defining test is **completed missions on unfamiliar faults**, with the donor disconnected and every move charged.

### Proposed algorithm

1. **Keep two histories.** SONAPSE maintains two independent recurrent states of the same frozen policy. One consumes locally corrected inputs and one consumes the donor interpretation. Both receive the action that actually happened, including overrides, and the same observed pickup events. Each branch costs an additional inference when active. Weights are shared. An unused branch cannot inspect a simulator copy.
2. **Challenge both explanations.** Track overlap agreement by direction, the centre constraint, impossible wall/resource overlaps, time since a reliable movement and plausible collision histories. A commanded movement is never automatically treated as successful. For changing scenes keep moved and blocked hypotheses, allow a small local scene-change explanation, and age old evidence. Inconsistent observations trigger a fresh assessment.
3. **Act on agreement.** If both histories rank the same move first, execute it and gather evidence. A correction may be wrong in distant cells and harmless now. Translate the disagreement into likely consequences for the next decision. Avoid assuming that high model confidence means a healthy sensor.
4. **Spend movement deliberately.** If the actions differ, compare the local action, the proposed action and an informative movement. SUPERMIX chooses among them. Begin with an explicit rule that favours a missing axis when it distinguishes plausible faults near an exit. Probe at most twice in the first eight decisions. A collision uses a move and a probe. The reference local protocol has the same opportunity.
5. **Discard bad advice without retaining its memory.** On rejection, continue from the local branch accumulated along the trajectory actually taken. Compare against switching just the latest input and against replaying the last four factual observations. This isolates how much damage survives in recurrent state. Nothing can undo a move already taken.
6. **Learn only the decision to intervene.** On development maps, fork the simulator at disagreements and roll each candidate to the horizon under matched future random events. Predict the change in mission success over continuing locally. Fit a depth-three tree, logistic score and small quantised network to identical features and outcomes. Deploy the simplest competitive rule. Simulator access and counterfactual outcomes are training-only. Evaluate new trajectories after fitting to detect changes in the states visited.

A difficult but useful baseline uses two shared-policy queries and an explicit rule. If predicted moves agree, take the agreed move. Otherwise choose the axis that can refute the largest number of distinct interpretations about those exits. Resolve remaining ties by the local action. If this rule wins, ship it and report the learned result as negative.

### Interfaces and limits

| Component | Proposed contract | Constraint |
|---|---|---|
| Source adapter | `observe(walls25, executed_motion) → evidence`, `finish() → bytes[4]` | Use emitted motion only. Disconnect before recipient reset. |
| Recipient | `reset(packet)`, `step(obs55) → command` | No map, seed, fault class, validity label, future frame or successful-move flag. Keep PICO action order N,S,W,E distinct from Courier N,E,S,W. |
| Diagnostic | `update(previous, current, last_command) → hypotheses` | May abstain from applying a correction. Mission scoring continues. |
| Selector | `choose(local, donor, evidence, probes_left) → action` | A maximum of two diagnostic overrides. Log overrides, blocked attempts and all model calls. |
| Audit | One record per source, target, sensor, scenario, checkpoint, method and episode | Training, selection and final evaluation have separate manifests. Include the first decision where compared policies diverge. |

**Engineering targets, still unmeasured.** Four bytes on the transfer channel. At most 1,024 extra mutable bytes, including additional recurrent state, buffers and selector workspace, plus 1,024 bytes of extra learned parameters or lookup tables. A second Core28 float32 state costs 112 bytes before buffers. Aim for at most twice the single-policy inference count and measure end-to-end timing separately. Report weights on disk, peak stack, heap, code, scratch, and every extra input or call. These limits are for the proposed C99 deployment. The reference Python graph retains lists of edges and does not meet an embedded-memory claim.

**First implementation ticket.** Preserve the pilot. Add a separate `v1/` implementation of the two histories and a four-way test with the same donor and matched local fallback. Cross immediate versus delayed advice with a single history versus two histories. Use the same decision rule in all four arms. Replay follow-up case 26 and two-row case 19 before adding training. Record the first incompatible reading, first changed action and both final scores. If dual histories never change an outcome, stop expanding the memory and investigate action choice.

## 4. A test that can reject the idea

### Controls that must be allowed to win

- **No advice.** Raw frozen policy, ordinary local calibration, fixed east–south and the best of all eight ordered perpendicular pairs chosen on development only. Include a simple mapper and reactive controller. Charge the donor identically or explicitly report a no-donor deployment.
- **Same information.** Immediate use, revocation, wait for a check, two-axis confirmation, the sender’s mask plus the best local fallback, explicit hypothesis filtering and the strongest tiny learned selector. A null packet must take exactly the same fallback as the control. Give all methods access to the same legal resource cues.
- **Attribution.** Run with the donor removed, a random donor, a wrong donor of equal fault count, a constant prior, a single hidden state, a reset state, random probes and fixed probes. Give a receiver with no useful packet the same extra inference budget. Record histories where action agreement made the second branch redundant.
- **Larger references.** AION particle filtering, SENTINEL, ASCENT c548, Prometheus visual odometry, APEX column calibration and an oracle with the real mask. Port only with interface tests. Report privileged and oversized controls separately. The oracle is a sensor reference, not a theoretical upper bound on navigation success.
- **Communication.** Compare four bytes with zero bytes and a larger raw transcript. Three 25-bit views plus two two-bit commands fit in ten bytes. Charge any motion-status bits, headers and later samples actually supplied. Never describe a fixed mask as a general compression result.

### Evaluation sequence

**Development.** Retire the attached cases from confirmation. Use them for debugging, then generate 512 new source–target groups to estimate paired variation and execution cost. Freeze the selection rule and the baseline winner before confirmation. If the strongest baseline is already within three points of the clean reference, measure a different declared failure regime in development or close the question. Do not quietly switch metrics after testing.

**Fresh test.** Start with a planning estimate of 2,048 paired groups per primary regime. Simulate power using the development discordance rate for the minimum improvement and harm margins. Increase the sample before opening the test if needed, or label the result underpowered. Group by sensor pair and map identity, deduplicate fingerprints across partitions, hold out entire fault shapes and map families, and generate the test only from a committed configuration. For scarce two-row masks use exhaustive unique pairs and multiple independent map draws per pair. Never count repeated masks as independent sensors.

| Regime | What changes | Question |
|---|---|---|
| Clean | Both sensors healthy, plus a separately reported stale message on a clean target | Does repair damage an already working agent? |
| Persistent | Same sensor on a different unseen map | Is transferred evidence useful immediately? |
| Replacement | Equal number of flips and same centre status, different positions | Can the receiver abandon wrong advice? |
| Structured replacement | Whole row or column differences, rotations and unseen shape combinations | Does it seek evidence in the right direction? |
| Scene change | A real door opens or closes, resources move, or a wall changes locally | Can transient world changes be kept separate from persistent faults? |
| Model mismatch | Delayed observations, intermittent flips, unknown cells, one-sided false walls | Can it recognise when the static solver is invalid? |

Generate map changes independently of the controller wherever feasible, preserve reachability and define what happens if an agent occupies a closing cell. Key exogenous randomness to time and world cell or sensor cell as appropriate. Where actions change the event itself, use matched prefixes and disclose the divergence. Fit on rectangles, reserve new maze structures, then reverse donor and recipient. Reverse transfer removes APEX odometry from the sender and is deliberately harder.

**Primary outcome.** For each group compute the fraction of missions completed by a source and one recipient. Average equally over the four predeclared primary strata of persistent, replacement, structured replacement and scene change. Report recipient success separately, with clean results as a safety condition. Repeat with one donor serving 2, 4 and 8 recipients as a secondary amortisation study. Each source costs one mission, even if it fails or abstains. For any comparison claiming a practical advantage, report total steps, wall-clock time, collisions, bytes and energy only if measured.

**Decision rule proposed before the next run**

| Decision | Required evidence |
|---|---|
| Useful transfer | On persistent faults, at least +5 percentage points in recipient success over the strongest local control and a paired lower confidence bound above zero. |
| Breakthrough candidate within this benchmark | At least +3 points in the primary joint outcome over the best eligible fixed or rule-based system selected on validation, with a lower confidence bound above zero. Meet the transfer, harm and resource requirements together. |
| Harm limits | Recipient lower confidence bound above −1 point on clean inputs and above −2 points separately in each replacement and scene-change stratum versus the matched local control. Report all wins turned into losses even if the average passes. |
| Learned contribution | The learned selector must beat its deterministic counterpart with identical features, information and inference allowance. Otherwise attribute the gain to the rule or representation. |
| Broader claim | Repeat on independently generated cases, more than one frozen checkpoint per task and a second sensor interface, with an independent rerun. Limit any claim to the tested domains. |

Use paired, sensor-clustered inference. Retain cross-condition dependence, resample checkpoints as a crossed factor when making checkpoint-population claims, and use simultaneous one-sided 95% bounds for the six primary requirements, for example Bonferroni at 0.05/6. Predeclare tie handling and a fixed number of resamples. For zero discordances add a finite-sample upper bound on the adverse-event rate at the independent-group level instead of treating a zero bootstrap width as certainty. Report denominators, effects, uncertainty and the complete win/tie/loss table. Stop at the registered sample size. A failed gate stays failed.

**Second-domain test.** In [AXIOM’s camera exchange task](https://github.com/kai9987kai/SONAPSE-AXIOM/blob/main/docs/GATE.md), use route observations and camera assignments in place of wall positions. Start with the equal-observation twin and an exact assignment baseline. Add a separately labelled variant with one paid check. Transfer the decision rule using features such as contradictory evidence, number of viable actions and remaining budget. Keep its parameters frozen. If it needs refitting, report architecture reuse. If the exact solver dominates, retain it.

## 5. What the portfolio contributes

The review screened 299 public repository names returned for kai9987kai. I retrieved 150 public READMEs, including all 52 repositories found under SONAPSE, SUPERMIX, SONAMIX and SUPERMIZ. I also checked the [SONAPSE index](https://github.com/kai9987kai/SONAPSE-central/blob/main/RESEARCH_INDEX.md), [SUPERMIX index](https://github.com/kai9987kai/SUPERMIX-central/blob/main/RESEARCH_INDEX.md), the [completion ledger](https://github.com/kai9987kai/SONAPSE-central/blob/main/research/completion_ledger.csv), earlier research roadmaps and the original COUNTERPOINT, WAYFINDER, RELAY, PICO, DSAG and PROMETHEAN briefs. The kit’s `portfolio.csv` distinguishes title screening from retrieved files, records Git blob identifiers and assigns a role to every named project plus 12 adjacent projects. Deeper checks focused on the code and reports relevant to the experiment. The only historical policies executed here were APEX and ASCENT.

| Existing finding or asset | Consequence for PARALLAX |
|---|---|
| [COUNTERPOINT V11](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT/blob/ad2da347c5ad83e1b4dbe91c2f8eb80b0a9e7355/VERDICT-v11.md) reported 8/8 consistency checks against Guarded with two inspections. Exploratory Retry and Parity scripts gave 0/8 and 1/8. | Test which observations a movement can reveal. Change the workload, fault mechanism and random seed. |
| [APEX calibration](https://github.com/kai9987kai/SONAPSE-SUPERMIX-APEX/blob/9c710e9fd63c5dfece9331b2651b203eb7893839/docs/TECHNICAL_REPORT.md) recovered 0.94% to 64.45% on an inverted column. A calibrated heuristic reached 64.06%. | Generalise the overlapping-view diagnostic and retain the conventional method. |
| [ASCENT three-seed results](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/blob/main/reports/REPLICATES_REPORT.md) show Core28 at 12.1% raw and 56.1% filtered under 5% flips. The [bias study](https://github.com/kai9987kai/SONAPSE-PICO-ASCENT/blob/main/reports/ROBUSTNESS_REPORT.md) shows losses on phantom walls. | Distinguish independent errors, random one-sided false walls and the pilot’s fixed inversion masks. They require different tests. |
| [AION E02](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/blob/main/evidence/E02_sentinel_perception.json) gives 57.27% for the particle filter and 53.91% for SENTINEL v3 when averaging eleven nonclean regimes equally. [Pico2-Prometheus](https://github.com/kai9987kai/Pico2-Prometheus/blob/main/src/pico2/sense.py) already includes visual odometry. | Evaluate against the stronger filter. Treat movement estimation and reversible belief tracking as established controls. |
| [TRANSFER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/VERDICT.md) reported 42.8% for a mapper, 19.4% for a GRU and 9.3% for reconstruction transfer on unseen classes. [GEOMETRIA](https://github.com/kai9987kai/SONAPSE-SUPERMIX-GEOMETRIA/blob/main/NEGATIVE_RESULTS.md) found a mean-state control explained much apparent graft recovery. | Transfer a testable sensor correction first. Compare any learned graft against the same physical evidence and a constant-state control. |
| [TETHER-II results](https://github.com/kai9987kai/SUPERMIX-central/blob/7e037f979b61897d0368dc91699757bceb01a34e/research/campaign_v/reports/CAMPAIGN_V_SCIENTIFIC_RESULTS.md) report 0.7% to 91.0% after independent fallback on fabricated specialist consensus. The [driver](https://github.com/kai9987kai/SUPERMIX-central/blob/7e037f979b61897d0368dc91699757bceb01a34e/research/campaign_iv/tether_ii.py) computes the fallback before choosing replacements. | Distinguish when an agent consulted a channel from when it used the result. Two copies of the same faulty sensor cannot independently verify one another. |
| [CROSSWIRE](https://github.com/kai9987kai/CROSSWIRE), [FAULTLINE](https://github.com/kai9987kai/FAULTLINE), [WAYFINDER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-WAYFINDER/blob/main/VERDICT.md) and [SYMBIOSIS](https://github.com/kai9987kai/SONAPSE-SYMBIOSIS) | Keep several compatible interpretations, test correlated failures, require a simple sufficient rule and disconnect the donor. |
| [PICO C99](https://github.com/kai9987kai/sonapse-pico-c99), [RELAY](https://github.com/kai9987kai/SUPERMIZ-SONAPSE-RELAY), [Studio](https://github.com/kai9987kai/SONAPSE-PICO-STUDIO) and [Pipeline](https://github.com/kai9987kai/SONAPSE-SUPERMIX-Pipeline) | Use state restore, replay and measured memory as engineering acceptance tests. A product could let a Unity designer reproduce the first sensor-driven NPC mistake. |

### Where novelty would have to come from

Motion-based calibration has substantial precedent. [Hardie et al., Applied Optics, 2000](https://doi.org/10.1364/AO.39.001241) used registered views to correct detector variation. [Arendt, Fixsen and Moseley](https://arxiv.org/abs/astro-ph/0002258) examined how movement patterns affect calibration. [Schneider et al., IEEE Sensors Journal, 2019](https://doi.org/10.1109/JSEN.2019.2893809) studied which trajectories carry enough information. [Wang et al., 2025 preprint](https://arxiv.org/abs/2506.13420) optimised robot movement for calibration.

[Rapid Motor Adaptation, RSS 2021](https://roboticsproceedings.org/rss17/p011.html) pairs a base policy with an adaptation module. [Skand et al., CoRL proceedings, 2025](https://proceedings.mlr.press/v270/skand25a.html) examine training under sensor loss. A particularly close [October 2026 preprint by Ziegler et al.](https://arxiv.org/abs/2610.36852) studies online input repair around a frozen locomotion policy in simulation. These precedents rule out broad claims about inventing self-calibration or external repair.

The narrow research opportunity is to show **when a tiny calibration transferred between distinct frozen controllers remains worth acting on, and how to avoid negative transfer under sensor replacement**. Quantify what can be known from motion, what a separate memory contributes and what the decision costs in lost missions. A useful falsification benchmark is a valid outcome if the proposed algorithm loses.

## 6. Build and publish in stages

| Stage | Output | Stop or proceed |
|---|---|---|
| Days 1–2 | Reproduce the four CSVs. Implement matched fallback and all eight fixed move pairs. Play back the two failure cases. | Stop on checksum drift or privileged inputs. |
| Days 3–7 | Two-history implementation, single-history and replay controls, explicit axis choice. Add column twins and real door changes. | If the simple rule wins, keep it as the reference. Isolate where the residual losses occur. |
| Week 2 | Fork development trajectories. Fit a tiny intervention selector, test shuffled targets, split by mask family and report the resource curve. | Train only when the explicit rules leave material headroom. |
| Week 3 | Pin models, budgets, generator, score code and a power-based sample size. Run locked simulation once, retain all outcomes. | Report failed conditions with examples. Do not retune against the locked set. |
| Week 4 | Independent checker, C99 parity and a replay of the first differing decision. Test reverse transfer if the first direction passes. | Promote only the smallest method that meets all gates. Schedule AXIOM separately if justified. |

This is a proposed four-week sequence for a CPU laptop. The duration of a powered run is unknown. Time 128 groups, extrapolate cost by arm, then cap workers and shard by group. Keep the earlier 15 GB free-disk floor. Store compact ledgers, seeds and selected traces. Do not clone the entire portfolio or download a new foundation model. The pilot requires no paid service.

### Ready-to-use Codex brief

```text
Build PARALLAX v1 in a new local working directory using the attached pilot
and research plan. Read local project rules. Keep the vendor files, checkpoints,
pilot scripts and evidence immutable. Start with python reproduce.py and verify
the four raw CSV digests. Use Python 3.12 and NumPy for the reference path.

Implement the first ticket in section 3. Create an observation-only adapter,
a matched local fallback, explicit dual histories, an intervention ledger,
an independent scorer and tests. Separate environment, policy and audit data.
Prove the indistinguishable-history and row/column tests before training.
No method may call the simulator, observe hidden motion or use instance IDs
at deployment. The source disconnects after one four-byte transmission.

Run development comparisons with frozen policies. Save episode records,
source IDs, parameter counts, peak memory, CPU time, calls and paired
win/tie/loss counts. Preserve negative results and the first divergent case.
If a cheap deterministic rule dominates, report it. Do not change the task
to rescue a model. Only fit an intervention selector if residual headroom
warrants it. Follow section 4 before using a newly generated test split.

Deliver runnable commands, tests, a short verdict, raw evidence, checksums
and a reproducible failure replay. Keep upstream repositories unchanged.
Do not claim deployment parity, safe transfer or novelty without the stated
evidence. Keep proposals, internal measurements and independent replications
separate in the report.
```

**First publication candidate**  
*When does a four-byte sensor correction transfer? A paired benchmark for negative transfer in frozen navigation policies.*

