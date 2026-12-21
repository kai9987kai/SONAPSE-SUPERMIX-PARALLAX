# What failed in PARALLAX v1

**A correct calibration helped some recipients, yet even a correct word could cost a mission.** The held-out comparison passed only the wall-opening criterion. The evidence does not establish non-inferiority on healthy sensors or after either replacement. The [verdict](VERDICT.md) shows all six effects and adjusted bounds, including the small and inconclusive changes.

## Agreement can prevent the observation that would correct it

On structured replacements the candidate rescued 195 mapper failures and lost 335 mapper wins. It never rejected the packet in 268 of those 335 regressions. On random replacements that happened in 83 of 121 regressions. The other 67 and 38 losses respectively had a rejection after the policies had already diverged. These are descriptions of trajectories selected by their outcomes. Earlier movement affects both rejection and success.

- In [maze 2851](studio/index.html?group=2851&regime=structured), the donor sent `00 00 E1 03`. The two proposals agreed on north on every tick. All 60 commands hit a wall. No resource was collected, no probe was paid, and no translation exposed the two-row replacement. The local mapper went west, then north, identified mask 1,998,848 at tick 2 and finished in 57 moves with zero collisions. The [decision log](runs/traces/confirm/02851-structured-benefit.agent.json.gz) and [physical record](runs/traces/confirm/02851-structured-benefit.audit.json.gz) keep these perspectives separate.
- In [column replacement 410](studio/index.html?group=410&regime=structured), the candidate went north while the mapper went west. It spent both probes going east at ticks 1 and 2. It did reject the hint and identify the correct mask at tick 8. It still finished with only four items. The mapper identified the mask at tick 2 and won in 55 moves. Correcting the perception did not refund the detour.
- In [column replacement 259](studio/index.html?group=259&regime=structured), the candidate probed east at tick 1. Both controllers identified the same mask at tick 2. Here the candidate won in 32 moves, while the mapper found four items in 60. Outcomes can differ after identical eventual identification.

There were 94 structured missions with two agreeing branches blocked throughout. In 78 the mapper also failed. Only the other **16** count as regressions of this kind. The corresponding count was 19 on random replacements. These extreme cases cannot explain every loss. [Trajectory counts](reports/decision-paths.json) · [Evidence and rejection counts](reports/diagnostics-confirm.json)

## Where the losses concentrate

These confirmation slices compare the candidate with the local mapper. Row and column slices partition the same structured cases as the two topology slices. Do not add them together. A maze is one of eight layouts for each structured device. Healthy maps have no sensor fault on either side.

| Condition and slice | Cases | Candidate | Mapper | Rescued | Lost | Difference pp |
|---|---:|---:|---:|---:|---:|---:|
| Structured, rows | 2,048 | 1,499 | 1,581 | 51 | 133 | −4.0039 |
| Structured, held-out columns | 4,096 | 3,107 | 3,165 | 144 | 202 | −1.4160 |
| Structured, rectangular | 5,376 | 4,171 | 4,280 | 171 | 280 | −2.0275 |
| Structured, maze | 768 | 435 | 466 | 24 | 55 | −4.0365 |
| Healthy, rectangular | 3,072 | 2,768 | 2,790 | 13 | 35 | −0.7161 |
| Healthy, maze | 1,024 | 751 | 790 | 16 | 55 | −3.8086 |

The healthy comparison is particularly informative. C spent **zero** explicit probes and rejected no packet. Yet it changed 798 trajectories and recorded 481 collisions against the mapper's 32. Agreement between two neural proposals can send the agent down a different path from a planner even when the correction is valid. Delayed rejection cannot by itself explain the healthy penalty.

## Breaking the sensor assumptions

The following diagnostics are outside the four primary regimes. The five 1,024-case stresses use the same subset of ordinary devices. A tie includes both agents failing.

| Stress | Cases | Candidate | Mapper | Rescued | Tied | Lost | Difference pp |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stale faulty hint, healthy target | 4,096 | 3,558 | 3,564 | 32 | 4,026 | 38 | −0.1465 |
| One-tick wall delay | 1,024 | 136 | 124 | 21 | 994 | 9 | +1.1719 |
| Missing cells | 1,024 | 10 | 10 | 0 | 1,024 | 0 | 0.0000 |
| Intermittent flips | 1,024 | 168 | 174 | 11 | 996 | 17 | −0.5859 |
| False walls | 1,024 | 142 | 142 | 10 | 1,004 | 10 | 0.0000 |
| Sensor replacement at tick 8 | 1,024 | 832 | 822 | 37 | 960 | 27 | +0.9766 |

Both policies struggled with incomplete frames. The binary solver skips them. The mapper's optimistic search can still plan through neutral 0.5 cells. A [separate change to frontier search](reports/EXTENSIONS.md) reduced blocked attempts through unknown cells from 3,316 to 395 for C. Success rose from 10 to 17 of 1,024, with 14 rescues and seven losses. This remains poor, and no original outcome was replaced.

## Explanations the experiments did not support

- **More history.** In the first development screen, switching to a mapper on rejection made the second history behaviorally irrelevant. The corrected pre-freeze factorial exposed its effect on actual commands. On primary confirmation cases, preserving local history changed 1,503 immediate paths and 428 delayed paths. Both net success differences were slightly negative. Four-frame recomputation also exceeded the live inference limit on some development ticks.
- **A learned selector.** A training oracle found enough opportunity to justify fitting. The linear model tied both prior and permuted-label scores on validation and trailed them on confirmation. The depth-three ensemble and quantized MLP did not enter the locked roster. The ranking cannot establish a learned advantage.
- **More accurate advice always helps.** In the separate packet control, an unrelated equal-weight word lost to the real one on retained sensors but led overall. Many wrong words were rejected early. Earlier fallback and changes in movement complicate credit assignment. The equal-horizon 11-byte transcript never changed a trajectory relative to the four-byte short word under this decoder.
- **General transfer.** The reverse direction showed a retained benefit, with the simpler axis rule matching or leading its scores. On AXIOM, a fixed conflict check, the benefit rule, the frozen linear model and its refit made identical purchase decisions. Paid observations brought extra information. No unique benefit of the learned selector was isolated.

[Mechanism comparisons](reports/MECHANISMS.md) · [Exploratory controls](reports/EXTENSIONS.md) · [All method and topology rows](reports/COMPARISONS.md)

## Scope and next test

The held-out evidence covers two specific released checkpoints in simulation. More layouts do not create more independent sensor identities. Power was limited near the specified joint and retained targets. The later internal sample reused the implementation and checkpoints. It supplied no independent replication. No device-level safety or generalization claim follows.

The clearest next hypothesis is an observation-only check for repeated **unchanged observations and identical proposed actions**, including cases where both proposals agree. A blocked command cannot be observed directly, and an unchanged patch may follow real motion. Compare a budgeted escape attempt with the unmodified axis rule and the mapper on fresh devices. Charge every attempt, track unnecessary turns with healthy inputs, and lock the comparison before looking at outcomes. This is an untested proposal. The present holdouts are spent.
