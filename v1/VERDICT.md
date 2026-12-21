# Decision on PARALLAX v1

**Keep the local mapper as the reference. The two-memory benefit rule did not qualify.** It passed one of six criteria. Its primary joint score was **81.9082%**, compared with **81.8573%** for the prespecified mapper. The highest observed score came from the shuffled-training-label control at **82.2835%**. The simpler axis rule led the eligible fixed strategies at **82.2744%**. These latter rankings are descriptive. Neither strategy was preselected for the six tests.

## What the packet earned

With a retained faulty sensor, the candidate completed 118 more missions than the mapper on 4,096 paired maps. Its lower bound exceeded zero, but the improvement fell short of the required five points. After structured replacement it lost 140 more missions than it rescued. Healthy sensors also showed a regression. The evidence does not establish non-inferiority on healthy inputs, random replacements or structured replacements. This leaves safety unresolved.

| Frozen endpoint | C wins / cases | Mapper wins / cases | Rescued · tied · lost | Difference pp | Adjusted lower pp | Requirement | Result |
|---|---:|---:|---:|---:|---:|---|---|
| Retained recipient | 3,462 / 4,096 | 3,344 / 4,096 | 202 · 3,810 · 84 | +2.8809 | +1.9043 | Estimate ≥ +5 and lower > 0 | Miss |
| Primary joint | 81.9082% | 81.8573% | 591 · 17,220 · 621¹ | +0.0509 | −0.2024 | Estimate ≥ +3 and lower > 0 | Miss |
| Healthy recipient | 3,519 / 4,096 | 3,580 / 4,096 | 29 · 3,977 · 90 | −1.4893 | −2.1240 | Lower > −1 | Miss |
| Random replacement | 3,299 / 4,096 | 3,351 / 4,096 | 69 · 3,906 · 121 | −1.2695 | −2.0752 | Lower > −2 | Miss |
| Structured replacement | 4,606 / 6,144 | 4,746 / 6,144 | 195 · 5,614 · 335 | −2.2786 | −3.2552 | Lower > −2 | Miss |
| Wall opening | 3,447 / 4,096 | 3,403 / 4,096 | 125 · 3,890 · 81 | +1.0742 | +0.2441 | Lower > −2 | **Pass** |

¹ The joint row shows raw paired counts for the 18,432 primary recipient cases. C won 14,814 of those missions and the mapper won 14,844. Structured devices had eight layout repeats and formed the largest stratum. The frozen estimand first averages within devices, then gives each of four regimes 25% weight. This explains the sign change from the pooled count. The resulting recipient means were 81.0465% and 80.9448%. A shared donor makes the joint difference exactly half the recipient difference.

The [internal protocol](PROTOCOL.md) fixed C = `benefit`, L = B = `mapper`, one donor per group and one pair of released checkpoints. Confirmation used 14,336 source missions and 31,744 conditions with all 20 methods, including failures and abstentions. The structured observations represent **768 sensor pairs**. Bounds use 50,000 paired cluster draws with a one-sided 95% family procedure across the six comparisons. The [standalone scorer](reports/confirm-independent.json) reproduced all 220 rows and all six decisions. [Full results](reports/confirm-results.json) · [All matched gains and regressions](reports/confirm-discordance.csv)

## Separate internal replication

The second sample used 1,536 fresh donor groups, 3,712 conditions and seven arms. Same implementation, research team and checkpoints. The estimates moved in the same direction on each endpoint. **Zero of six tests passed.** The separate adjusted lower bounds include the sparse-event safeguard on four endpoints. There is no pooling and no independent external replication.

| Endpoint | C / mapper successes | Rescued · tied · lost | Difference pp | Adjusted lower pp |
|---|---:|---:|---:|---:|
| Retained, 512 cases | 436 / 422 | 22 · 482 · 8 | +2.7344 | −2.1561 |
| Joint, 2,048 primary cases | 80.7617% / 80.7129% | 63 · 1,924 · 61 | +0.0488 | −0.6836 |
| Healthy, 512 cases | 430 / 435 | 1 · 505 · 6 | −0.9766 | −3.4949 |
| Random, 512 cases | 405 / 414 | 5 · 493 · 14 | −1.7578 | −5.6817 |
| Structured, 128 pairs × 4 maps | 375 / 385 | 21 · 460 · 31 | −1.9531 | −5.6641 |
| Wall opening, 512 cases | 436 / 429 | 15 · 489 · 8 | +1.3672 | −3.0187 |

The replication's raw primary recipient totals were 1,652 and 1,650. Its smaller sample makes the lower bounds wide. The strongest eligible confirmation challenger, `axis`, was outside this seven-arm roster. Its matched packet controls were evaluated separately as an exploratory diagnostic. [Repetition results](reports/replication-results.json) · [Second scorer](reports/replication-independent.json) · [All rates, topology slices, factorial contrasts and projections](reports/COMPARISONS.md)

## Interpretation

A correct packet can help before the local solver identifies both axes. In 268 of the 335 structured losses the candidate never rejected the stale hint. In [group 2851](studio/index.html?group=2851&regime=structured), both memories tried north 60 times and never moved. The mapper turned west and finished in 57 moves. This is an extreme example. [Sixteen structured regressions](reports/decision-paths.json) involved uninterrupted agreement on blocked commands.

Neither the five-seed fit nor the second memory earned a general improvement. Diagnostic controls outscored the trained linear policy. New weights, a new threshold, or a policy chosen after inspecting this ranking would require a new experiment. The present evidence is conditional on simulated missions, the stated fault model and these exact checkpoints.

[Research report](REPORT.md) · [Limitations and failure cases](NEGATIVE_RESULTS.md) · [Run locally](README.md)
