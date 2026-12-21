# What changed the missions?

**Waiting for a useful observation mattered more than retaining a second hidden state.** The strongest simple communication rule paid to test an informative direction on disagreement. The extra benefit threshold in C missed some of those opportunities. None of the following descriptive comparisons changes the [decision](../VERDICT.md).

## First give local software a chance

The [selection rule](selection-design.json) was recorded before development. Among 512 development groups, 384 supplied training episodes and 128 supplied validation. The primary validation score is the average of four percentages, each with the stated denominator. The retained, random and scene rows share 64 donors. Structured uses 32 row pairs. Healthy is a separate 32-map check. The [development CSV](development.csv) has per-method numerators, sample sizes and donor totals for train, validation and all. The original and revised history screens have different IDs.

| Development control | Validation recipient success, equal regime weights |
|---|---:|
| Uncorrected Core28 | 20.7031% |
| Clean Core28 and true-mask Core28 | 69.9219% each |
| Passive local | 60.9375% |
| Ordered NW, NE, SW, SE | 65.2344%, 60.9375%, 65.2344%, 63.2813% |
| Ordered WN, WS, EN, ES | 63.2813%, 61.7188%, 66.0156%, 59.7656% |
| Random ordered pair, keyed by initial observation | 62.5000% |
| Seek an unobserved axis | 61.7188% |
| Compatible-mask filter, bounded search, two local forwards | 67.9688% each |
| Reactive view only | 2.7344% |
| Mapper with no message | **85.1563%** |
| Checked map / immediate map | 85.1563% / 82.8125% |
| Trust / one compatible movement / two axes | 37.8906% / 74.6094% / 77.7344% |
| Immediate single / immediate dual | 66.4063% / 66.0156% |
| Delayed single / delayed dual / continuous pre-activation | 74.6094% / 74.6094% / 74.2188% |
| Reset history / recompute last four frames | 66.0156% / 66.4063% |
| Prefer local on disagreement / task first | 84.3750% / 80.4688% |
| Axis / benefit-blind check / benefit | 84.3750% / 82.8125% / **84.7656%** |
| Empty / constant / shuffled packet / wrong five-bit word, axis receiver | 85.1563% / 85.5469% / 85.9375% / 84.7656% |
| Three-frame correction / transcript | 84.3750% / 84.3750% |

The mapper searches a sliding 15×15 map for nearby resources and frontiers. It uses the common bits of compatible healthy or five-fault solutions when only one axis is known. A clean observation fed to Core28 alone does not provide that planning ability. The clean and true-mask neural arms therefore cannot be treated as upper bounds for the mapper. The checked map tied L on score and interventions but stored additional information. The mapper became both L and B. Among the three nominated rules, the benefit rule won by less than one validation point. This was a small basis for choosing a complex intervention.

A static complete mask already follows from the two anchored translations. The two-axis arm mainly changes when a neural policy takes over. The one-check `compatible` arm adds the healthy-or-five constraint. Its four primary validation outcomes matched D1 on every case. Three-frame packets and transcripts also matched, while the repeated diagnostic with fresh groups is reported [separately](EXTENSIONS.md).

### Reused comparison code

These results use the actual pinned implementations on compatible observations. The sizes follow their separate source conventions. The direct reset array column counts only top-level array payloads discoverable at initialization. It omits Python containers, object overhead, lazy allocations and nested arrays. It is **not** an embedded memory measurement. [Source identities](../UPSTREAM_NOTICES.md) · [Component counts and matched pairs](attribution.json)

| Method | Executed motion input | Reported state B | Direct reset arrays B | Validation R |
|---|---|---:|---:|---:|
| ASCENT c548 | No | 548 | 2,329 | 21.8750% |
| AION particle perception | No | 18,144 | 17,856 | 18.3594% |
| AION Sentinel | No | 22,328 | 21,952 | 29.6875% |
| Prometheus visual odometry v2 | No | 8,224 | 22 | 20.3125% |
| APEX ColumnCalibration | Yes | 33 | 33 | Evaluated in reverse only |

c548 entered the local screen under its declared compact-state convention. The larger filters were validation-only references, outside the eligible budget. ColumnCalibration requires the APEX motion interface. Its stripe hypothesis differs from these five-cell faults. These figures measure that mismatch on this task and do not reproduce the source projects' benchmark scores.

## Timing and memory

The initial development implementation routed every rejected state back to the mapper. Neither hidden history could affect subsequent commands. Across 1,600 conditions the immediate second history spent 26,984 extra forwards, changed zero paths and affected zero wins. The delayed second history spent 21,859 extra forwards and also changed zero paths. The `mapped_` results and [original analysis](../runs/history/reports/development.json) preserve that diagnostic. The [second screen](../configs/mechanism.json) isolated the history effect before freezing. After use and rejection, its policies continued the local-input GRU from either a mixed or an uncontaminated history. All arms still followed L on missing or immediately rejected advice.

On that revised development screen immediate dual changed 139 paths, rescued 12 wins and lost 11. Delayed dual changed four paths and no wins. Early continuous pre-activation was tested separately. Four-frame replay reset to zero at rejection and consumed the available factual local prefix, up to four frames. Across 685 rejection restores and 1,600 episodes it replayed 1,295 frames for a total of 75,565 forwards in 74,270 moves. This exceeds the live-call budget on some ticks. See [the attribution record](attribution.json).

### Held-out contrasts

Raw counts below span the 18,432 paired primary conditions. Percentage-point differences preserve the registered equal-regime weights. A path changes when its actual command string differs. Diagnostic charges are recorded separately. These are comparisons of **whole policies** on matched inputs. They do not identify the causal effect of a single move within a selected trajectory.

| Left minus right | Paths changed | Rescued | Tied | Lost | R difference pp | Extra GRU calls |
|---|---:|---:|---:|---:|---:|---:|
| Immediate dual − single | 1,503 | 140 | 18,140 | 152 | −0.0529 | +368,837 |
| Delayed dual − single | 428 | 36 | 18,337 | 59 | −0.0936 | +294,946 |
| Delayed − immediate, single | 8,069 | 1,861 | 15,912 | 659 | +6.2520 | −30,730 |
| Delayed − immediate, dual | 7,674 | 1,811 | 16,001 | 620 | +6.2113 | −104,621 |
| Benefit − task first | 1,901 | 517 | 17,822 | 93 | +1.9633 | −39,507 |
| Axis − benefit | 2,093 | 287 | 18,023 | 122 | +0.7324 | −14,890 |
| Axis − blind check | 1,085 | 322 | 18,053 | 57 | +1.1007 | −23,651 |
| Axis − mapper | 4,059 | 596 | 17,375 | 461 | +0.8341 | +856,376 |
| Linear − benefit | 4,141 | 470 | 17,650 | 312 | +0.6104 | −16,426 |
| Linear − shuffled labels | 3,027 | 257 | 17,876 | 299 | −0.1404 | +3,133 |
| Linear − prior | 2,974 | 260 | 17,877 | 295 | −0.1017 | +2,706 |
| Shuffled labels − prior | 88 | 9 | 18,421 | 2 | +0.0387 | −427 |
| Four zero bytes − mapper | 0 | 0 | 18,432 | 0 | 0.0000 | +768,771 |

The interaction (immediate memory effect minus delayed memory effect) was +0.0407 recipient points. Across **all** 31,744 confirmation cases, I2 changed 2,651 paths, rescued 224 and lost 235 for 588,559 extra calls. D2 changed 428 paths, rescued 36 and lost 59 for 491,809 extra calls. The first different command in each pair followed or coincided with rejection. In the new internal sample the primary memory effects were −0.0488 and +0.0488 points, while delaying improved the single and dual arms by 5.1270 and 5.2246 points. The overall result does not justify more recurrent capacity.

[Per-condition timing estimates](COMPARISONS.md) · [Raw contrasts including probe debits](decision-paths.csv) · [Equal-weight summaries](decision-paths.json) · [Recompute from the sealed records](../tools/decision_paths.py)

## What a check costs

In the two development exit fixtures the raw patch and hint match. Changing the visible resource from sensor position 1 to 2 changed the local proposal from west to north while the corrected branch still requested north. Both final moves were north. The first was charged as a probe. The second followed agreement and left both probes unused. The action alone cannot recover the research cost.

On the primary sample C used 3,302 diagnostics. The axis rule used 5,897. They differed on 2,402 probe schedules but 309 of those had identical physical paths. In structured replacements alone the axis rule spent 1,065 extra probes, including 272 extra blocked probes, yet had 4,083 fewer collisions overall. It rescued 172 of C's failures and lost 37 of C's wins. This almost recovered the mapper's score, falling five wins short. Both the information content and the cost of a chosen direction matter.

The [full diagnostics](diagnostics-confirm.json) include the remaining regimes. Across all conditions C used 1,381,292 moves, of which 4,619 were explicit diagnostics and 1,376,673 were passive task decisions. There were 634 blocked diagnostics and 2,858 overrides of the logged base command. Every charged check consumed one allowance, including a failed attempt or an unchanged command. C spent 1,381,292 local and 130,046 additional forwards. The mapper used no GRU. The empty-message arm matched the mapper's commands on every case, with extra unused local computation. Identity of behavior alone does not establish cost parity.

## Training-only branches

The first eligible disagreement was sampled before observing its eventual outcome. Four distinct commands were rolled out to the horizon from restored simulator and policy state. An extra same-command debit, when needed, reproduced the original choice exactly. The training panel included 192 retained, 192 random, 96 structured and 192 wall-opening conditions. An oracle could have rescued 1, 8, 7 and 3 of them, respectively. The weighted 3.3854-point opportunity exceeded the two-point threshold for training.

There were 162 decisions from 89 training groups. Their 648 signed labels comprised 31 positive, 29 negative and 588 ties. Of 97 rule checks, 86 matched a proposed task action. At seven checks a task alternative could have won where the rule lost. One chosen probe won when both task actions failed. On three occasions the rule skipped a probe when only a probe could win. The forked continuations are diagnostics of the available choices under one fixed continuation. They are unavailable to the deployed selector.

| Five-seed or prior alternative | Exported bytes | Validation R | Confirmation R |
|---|---:|---:|---:|
| Depth-three tree ensemble | 116 | 83.5938% | Outside roster |
| Linear | 48 | 85.1563% | 81.6569% |
| Six-unit MLP ensemble | 671 | 84.3750% | Outside roster |
| Linear with shuffled labels | 48 | 85.1563% | 81.7973% |
| Zero prior | 6 | 85.1563% | 81.7586% |

The linear model improved only 0.3906 validation points on the deterministic benefit rule. The one-point requirement kept C deterministic. On confirmation the fitted linear policy beat C but trailed the simpler axis rule, shuffled labels and prior. Shuffled labels changed only 88 primary paths from the prior. The 0.0092 joint-point lead of the shuffled-label control over the axis rule is a descriptive ranking, with no additional significance claim. No learned improvement is established.

[Training forks](headroom.json) · [Features, seeds and model hashes](training.json) · [Original selection](before-training.json) · [Development results](development.json)
