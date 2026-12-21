# Separate transfer and control studies

The two locked samples were scored before these exploratory runs. None of the results below is part of a promotion test. The [standalone recount](secondary-verification.json) covers 13,248 reverse receiver missions, 204,800 camera delivery decisions, 51,968 packet-control missions and 4,864 erasure-study rows. Its [source](../tools/secondary_score.py) imports no PARALLAX policy or scoring module. It shares AXIOM's released classifiers and input loaders.

## Sending the message in reverse

PICO saw its previous **command**, never its executed displacement. Its first two attempted commands were east and south. APEX received one four-byte estimate, its own wall readings, beacon and actual motion. Its two branches shared the factual visit log. No beacon direction was presented as proof that a particular cell was free. The new draw used rectangular maps with disjoint fingerprints and sensor identities. It included 512 ordinary, 128 healthy and 80 structured identities with four maps per structured pair.

PICO won 578 of 960 missions. It sent 892 complete estimates including 314 on failures, with 68 abstentions. Its 1,920 scheduled checks included 471 collisions and 1,450 overrides of its proposed task move. The donor used 45,348 Core28 calls. Each matched APEX receiver faced 1,472 cases on those deployments. Totals across the rows share donors.

| APEX policy | Retained / 512 | Random / 512 | Structured / 320 | Healthy / 128 | Calls | Probes |
|---|---:|---:|---:|---:|---:|---:|
| Raw | 159 | 195 | 181 | 121 | 49,761 | 0 |
| Local calibration | 452 | 457 | 251 | 121 | 33,959 | 0 |
| Original column diagnostic | 160 | 196 | 191 | 121 | 49,453 | 0 |
| Trust | 474 | 134 | 76 | 121 | 45,884 | 0 |
| Immediate check | 474 | 440 | 218 | 121 | 34,867 | 0 |
| Delayed check | 452 | 457 | 229 | 121 | 34,740 | 0 |
| Axis | 474 | 458 | 258 | 121 | 39,507 | 513 |
| Benefit | 474 | 457 | 255 | 121 | 39,820 | 331 |
| True mask, privileged | 479 | 479 | 300 | 121 | 31,220 | 0 |

The benefit rule rescued 23 and lost 1 retained mission (+4.2969 recipient points), rescued 7 and lost 7 random missions, and rescued 11 and lost 7 structured missions (+1.25 points). The latter included 51 versus 48 wins on row swaps and 204 versus 203 on column swaps. Healthy outcomes were identical. The joint improvements were +2.1484, 0, +0.6250 and 0 points. Axis did at least as well by raw score in all four panels. No extra inference is warranted from 16 row and 64 column identities, one topology and one model pair.

[Plan](../supplement/reverse-plan.json) · [Matched rates, costs, rescues and losses](reverse.json) · [Inputs](../runs/supplement/reverse-inputs.json) · [Compact trajectories](../runs/supplement/reverse/)

## Does buying another observation help on AXIOM?

These are **real classifier inputs on reused benchmark schedules** with simulated deliveries. Each row has 2,560 trips from streams 20–39 of the given alphabet. Words, boards and sensor pools recur across schedules. Retain each row separately. EX1 uses a one-byte prior on wiring. Frame sums the integer likelihoods over all 24 assignments for each of 256 words. MAP takes the maximum instead. Strict chooses between the frame order and its unheard-position swap. Rank allows a source-defined exception. Free uses unrestricted prior-weighted ordering. Each paid action buys one 416-byte voice observation and loses one navigation tick. [Detailed methods](EXCHANGE_METHODS.md) · [Source credits](../UPSTREAM_NOTICES.md)

| Alphabet | Schedule | Frame | MAP | Strict | Rank | Free | Buy on conflict¹ | Queries¹ | Always buy |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0123 | Drift | 1,466 | 1,463 | 2,178 | 2,187 | 2,217 | 2,211 | 868 | 2,314 |
| 0123 | Independent | 1,466 | 1,463 | 1,445 | 1,445 | 1,410 | 1,741 | 628 | 2,314 |
| 0123 | Bursts | 1,466 | 1,463 | 1,822 | 1,825 | 1,820 | 1,991 | 775 | 2,314 |
| 0123 | Swaps | 1,429 | 1,425 | 1,777 | 1,779 | 1,779 | 1,848 | 547 | 2,313 |
| 6789 | Drift | 1,448 | 1,449 | 2,121 | 2,135 | 2,178 | 2,168 | 867 | 2,281 |
| 6789 | Independent | 1,448 | 1,449 | 1,442 | 1,442 | 1,395 | 1,733 | 639 | 2,281 |
| 6789 | Bursts | 1,448 | 1,449 | 1,787 | 1,797 | 1,791 | 1,945 | 727 | 2,281 |
| 6789 | Swaps | 1,400 | 1,397 | 1,737 | 1,740 | 1,746 | 1,801 | 526 | 2,279 |

¹ The conflict rule, frozen benefit rule, frozen linear selector and refitted selector chose **the same action on every one of the 20,480 held-out decisions**. That includes which missing position to hear. Each made 5,577 purchases, transferring 2,320,032 additional bytes over the eight matched panels. Always buying used 8,519,680 extra bytes. These totals describe workload across shared schedules. The discrepancy counts and per-stream outcomes can be checked directly in the [raw arrays](../runs/supplement/exchange/).

The decision adapter is hand-designed. It maps wiring support, prior consistency, proposal gaps and the two missing positions into the twenty features. The refit used only disagreements from 0123 streams 0–19. It received 10,876 signed targets from 2,719 disagreements, including 5,834 positives and 562 negatives. The same five development seeds resampled whole linked streams. The resulting [48-byte readout](../runs/supplement/exchange/refit.px) differed from the [frozen artifact](../models/linear.px) but delivered no decision advantage. Neither learning nor refitting explains the paid gains.

On both drift panels the unrestricted free prior beat buying on conflict. Always buying led in raw deliveries on every panel. A four-point fee times the purchase fraction, applied only as sensitivity, changed the 0123 drift ranking to 86.60 for free and 86.39 for always buying. The corresponding 6789 drift values were 85.08 and 85.10. Reducing the deadline removed one correct delivery on the 6789 bursts conflict arm. The high value of a paid signal on independent wiring is evidence for **additional information**. It supplies no general transfer claim.

The zero-information twin swaps both missing speech positions and their wiring. Free camera IDs and both heard speech IDs matched on all 40,960 original schedule entries. Among the 20,480 held-out decisions, 15,414 twins had different true orders. A free deterministic decision cannot resolve both orders on such an identical input with the same incoming state. The two-order accuracy sum was preserved on unpurchased strict choices. The mirrors are counterfactual and excluded from the observed delivery rates. The second scorer enumerated all 6,144 word-assignment terms per held-out packet, reconstructed the two possible paid readings and checked the time penalty against 10,240 paired navigation runs.

[Plan](../supplement/exchange-plan.json) · [Results, usage, stream contrasts and training split](exchange.json) · [Classifier and environment pins](../supplement/axiom/source-index.json)

## What information does the four-byte word add?

Two receivers each faced seven assignments on all 3,712 conditions of the 1,536-group internal replication. This is an intervention on a reused sample. It cannot add 51,968 independent observations to the experiment. The [plan](../supplement/message-plan.json) was saved during primary execution after seeing that some validation negative controls scored well.

Each recipient panel below uses 512 cases per primary condition. R and J are the equal-weight primary percentages. Rescue / loss counts compare the **full** packet with the indicated row across those 2,048 cases. Probes and forwards count all 3,712 cases, including stresses.

| Receiver | Assignment | Retained | Random | Structured | Opening | R | J | Full rescued / lost | Probes | Forwards |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mapper | No wire | 422 | 414 | 385 | 429 | 80.5664 | 80.7129 | — | 0 | 0 |
| Benefit | Complete mission | 436 | 405 | 375 | 436 | 80.6641 | 80.7617 | — | 526 | 176,004 |
| Benefit | Empty | 422 | 414 | 385 | 429 | 80.5664 | 80.7129 | 63 / 61 | 0 | 161,597 |
| Benefit | Constant clear | 423 | 411 | 381 | 430 | 80.3223 | 80.5908 | 67 / 60 | 0 | 172,066 |
| Benefit | Permuted packet | 418 | 416 | 378 | 431 | 80.2246 | 80.5420 | 71 / 62 | 231 | 169,062 |
| Benefit | Unrelated five | 429 | 416 | 386 | 434 | 81.2988 | 81.0791 | 67 / 80 | 498 | 165,933 |
| Benefit | Three-frame word | 432 | 407 | 384 | 435 | 80.9570 | 80.9082 | 18 / 24 | 355 | 169,796 |
| Benefit | 11-byte transcript | 432 | 407 | 384 | 435 | 80.9570 | 80.9082 | 18 / 24 | 355 | 169,796 |
| Axis | Complete mission | 436 | 410 | 374 | 434 | 80.7617 | 80.8105 | — | 936 | 174,918 |
| Axis | Empty | 422 | 414 | 385 | 429 | 80.5664 | 80.7129 | 52 / 48 | 0 | 161,597 |
| Axis | Constant clear | 423 | 411 | 381 | 430 | 80.3223 | 80.5908 | 52 / 43 | 0 | 172,066 |
| Axis | Permuted packet | 418 | 416 | 376 | 431 | 80.1270 | 80.4932 | 64 / 51 | 349 | 168,506 |
| Axis | Unrelated five | 429 | 417 | 382 | 431 | 81.0059 | 80.9326 | 54 / 59 | 770 | 166,218 |
| Axis | Three-frame word | 433 | 409 | 383 | 434 | 81.0059 | 80.9326 | 14 / 19 | 587 | 169,060 |
| Axis | 11-byte transcript | 433 | 409 | 383 | 434 | 81.0059 | 80.9326 | 14 / 19 | 587 | 169,060 |

Both receivers exactly reproduced all local commands when the four bytes were zero, giving 7,424 identical fallback paths. All 3,712 full-message benefit trajectories reproduced the separate internal run. Short words could convey 764 complete estimates, compared with 1,446 after the full donor mission. The 11-byte transcript and four-byte short word produced the same path in all 7,424 matched comparisons. They use the same three-frame evidence. These receivers decode the transcript to a mask, so this check establishes representation equivalence only for this decoder.

Every four-byte condition cost 14,848 wire bytes per receiver arm. The transcript cost 40,832. The wrong five-bit control excludes both actual sensor masks. It can be rejected quickly. For example the benefit rule rejected it on 500 of 512 retained cases, compared with zero rejections of the correct full message there. It trailed the full message on retention but outscored it overall. This is a control failure for the general information claim. It does not justify sending false advice. The permuted-packet intervention here is separate from permuting training labels in confirmation.

[All paired counts and costs](message-controls.json) · [Raw message trajectories](../runs/supplement/messages/)

## Missing measurements

The frozen evidence solver skips incomplete frames. The GRU receives 0.5 for missing cells. The frozen planner's strict greater-than-0.5 wall test treats that value as traversable. An [explicit-unknown alternative](../parallax/erasure.py) instead stops search at the frontier. A paired retained-sensor check verified that this change leaves fully observed commands identical.

| Sample | Original wins | Frontier wins | New wins / lost wins for each policy | Candidate blocked unknown moves, before → after |
|---|---:|---:|---:|---:|
| [Development](erasure-development.json) / 64 | 4 | 5 | 2 / 1 | 147 → 16 |
| [Confirmation](erasure-confirm.json) / 1,024 | 10 | 17 | 14 / 7 | 3,316 → 395 |
| [Internal replication](erasure-replication.json) / 128 | 0 | 2 | 2 / 0 | 381 → 37 |

The benefit rule and the mapper had the same mission outcomes within each variant. The frontier change helped some trajectories and harmed others. Only 17 of 1,024 confirmation missions finished. This is still a failure under missing data. No score was substituted. The [erasure plan](../supplement/erasure-plan.json) and the raw [erasure records](../runs/erasure/) are separate from the frozen estimands.
