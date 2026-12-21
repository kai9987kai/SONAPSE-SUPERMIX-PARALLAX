# When should a navigator spend a move checking advice?

**SONAPSE × SUPERMIX PARALLAX v1** · Local simulation study · [Verdict and simultaneous bounds](VERDICT.md) · [Matched replays](studio/index.html)

## Finding

A four-byte sensor correction from an unrelated mission helped the next navigator when both had the same faulty sensor. With a new sensor, the intervention sometimes prevented the very movement needed to reveal that the correction was stale. Compared with a no-message mapper, the two-memory benefit rule gained **2.8809 percentage points** of retained completion and lost **2.2786** after structured replacement. Its mean joint advantage was **0.0509 points**, with an adjusted lower bound of **−0.2024**. It passed one of six criteria. Keep the mapper as the reference.

The highest observed joint score was 82.2835% for a shuffled-training-label control. Among eligible fixed strategies, a simpler axis rule scored 82.2744%. Both exceeded the nominated candidate's 81.9082%. Neither was selected for confirmation. Their ordering provides no evidence that learning helped.

## Design

A frozen APEX W4 courier had to reach a resource and return home. Its first two scheduled commands cost real moves. It knew which moves succeeded. Translated 5×5 wall readings constrain the differences between inversion bits on the sensor. The occupied centre anchors those equations. On a static map, one verified translation on each axis suffices to recover a fixed mask. A single axis leaves entire rows or columns ambiguous.

The donor sent one four-byte mask or abstention after its last normal view. Frozen PICO Core28 then had 60 moves on an independent map to collect five items. It received the prior command but no motion readout. An unchanged patch can follow real movement or a collision. [Concrete indistinguishable histories](PROTOCOL.md) establish a narrow limit on exact calibration from that prefix.

The local comparator integrated common calibration evidence into a sliding map and searched for resources or a frontier. The candidate maintained local and donor-corrected recurrent states along the same path. It followed agreement. When the proposals differed, it compared the exits in dispute, informative sensor translations, likely traversal and task cost. At most two diagnostic attempts could be paid during ticks 0–7. Rejection returned control to the mapper already following that path. No decision could recover a spent move.

The [internal freeze](runs/freeze/protocol.json) followed 384 training and 128 validation groups. Confirmation used 14,336 donor deployments and 31,744 matched recipient conditions across 20 methods. Donors completed 12,278 missions and sent 13,443 complete packets, including 1,179 from failed missions. All 893 abstentions remained in the comparison. There were 4,096 ordinary device groups, 4,096 healthy maps and 768 structured device pairs on eight layouts each. Column replacements and maze layouts were held out of development.

## Results and interpretation

The joint score gives the donor and receiver equal weight. It averages retained, random, structured and wall-opening regimes equally, after grouping layout repeats by device. The sender is shared, so a three-point joint gain requires a six-point mean recipient gain. In this study the recipient difference was just +0.1017 points. Pooling all maps instead would give structured replacements extra weight and reverse the sign. Both raw counts and the registered estimate are in the [six-test table](VERDICT.md).

The retained effect rescued 202 prior failures and lost 84 prior successes. The positive lower bound of +1.9043 did not compensate for missing the five-point effect target. Healthy performance fell 1.4893 points, random replacement fell 1.2695 and structured replacement fell 2.2786. The adjusted bounds failed all three non-inferiority requirements. Safety remains unresolved. A scheduled wall opening while the device stayed fixed was the one passing condition (+1.0742 points).

In [maze 2851](studio/index.html?group=2851&regime=structured) both memories repeatedly chose north into a wall. The mapper went west and escaped. In [case 410](studio/index.html?group=410&regime=structured) the candidate corrected itself but ran out of time. In [case 259](studio/index.html?group=259&regime=structured) an early eastward check instead accompanied a win. The [negative results](NEGATIVE_RESULTS.md) quantify these patterns and the failures with missing, delayed and intermittent observations.

### What earned its cost?

**Timing.** Within the neural factorial, waiting for a compatible translated observation improved primary receiver success by 6.2520 points with one state and 6.2113 with two. Preserving a second history changed actions but reduced completion by 0.0529 points with immediate use and 0.0936 with delayed use. The interaction was +0.0407. This comparison isolates history after rejection within the factorial. Its controls use a neural continuation after actual advice use, while the nominated candidate returns to the mapper.

**Movement.** The axis rule took 1,065 more diagnostic attempts than the candidate on structured swaps. It had 4,083 fewer collisions overall in those missions, rescued 172 candidate failures and lost 37 candidate wins. Even so it finished five wins behind the mapper on that panel. Where a diagnostic goes matters as much as whether the agent takes one.

**Learning.** Training-only action forks suggested 3.3854 points of recoverable opportunity under a fixed continuation. Just 60 of 648 action labels were nonzero. Across five fixed seeds, the linear selector tied a prior and the shuffled-label control on validation. It missed the one-point improvement required for replacing the rule. It also trailed both on confirmation. [Matched alternatives and intervention costs](reports/MECHANISMS.md)

**Information.** On the separate internal sample, a four-byte short estimate and an 11-byte transcript covering the same three observations yielded identical actions under the tested decoder. An unrelated five-bit word scored better overall than the true donor word in both receiving rules, despite weaker retained performance. The full comparison therefore cannot attribute the overall score to transmitted information alone.

## Statistical and engineering limits

The procedure used 50,000 paired cluster resamples with one-sided family error 0.05 across six bounds and an extra conservative guard for sparse events. The [planning simulations](reports/power.json) gave only 34.99% probability of passing all six at the two point thresholds under the specified scenario, versus about 97.45% for a broad improvement. Coverage checks on [linked synthetic panels](reports/coverage-linked.json) exercise particular sampling laws. Neither they nor extra layouts guarantee population coverage across new devices.

A separately seeded internal repetition used 1,536 donor groups and 25,984 receiver episodes with seven methods. It gave +2.7344 retained and +0.0488 joint points and passed zero criteria. Both samples use the same two checkpoints, implementation and team. No independent external replication was performed.

The [retention scenarios](reports/COMPARISONS.md) reweight the observed rates. With one donor and one recipient, the estimated difference changes sign near 30.6% retention for random swaps and 44.2% for structured swaps. With eight recipients, a 50% retention scenario gives +0.7161 and +0.2677 joint points respectively. These calculations hold response rates fixed. They are projections, without new mission observations or confidence claims.

The three-worker confirmation stages spanned 5,294 seconds and consumed 9,930.97 measured worker CPU seconds. They yielded 14,404,472 compressed payload bytes and 29,211,530 receiver moves. The candidate used 1,511,338 Core28 calls, against zero for the mapper. The [C99 implementation](native/README.md) required an estimated 688 extra mutable bytes on Windows ARM64 and 912 on x64. Both targets matched the registered packets and decisions. Stack totals exclude operating system and imported library internals. [Timing and scope](native/README.md) · [Cost receipts](reports/runtime-cost.json) · [Verification](reports/verification.json)

The independent observation and movement equations matched all 660,864 receiver records across the two held-out samples, including 30,394,682 commands. This check shares the original policies and map generators. The [post-campaign timing](reports/post-timing.json) found a median / p95 of 4.1 / 11.4 microseconds for C on ARM64, compared with 1.1 / 3.0 for the mapper. Both same-host measurements favored the mapper for speed.

## Transfer beyond the primary task

In the reverse direction, PICO sent to APEX without access to executed motion. Benefit won 474 versus 452 retained missions out of 512, tied 457 to 457 on random replacements, and won 255 versus 251 of 320 structured missions. Axis matched or exceeded it on all four panels. On AXIOM's camera exchange, the conflict rule, deterministic benefit rule, frozen linear readout and refitted readout made identical choices on all 20,480 held-out decisions. Extra observations helped, with 416 bytes and one navigation tick charged per purchase. There is no demonstrated learned cross-domain advantage. [Exploratory studies](reports/EXTENSIONS.md) · [Related work and limits on novelty](reports/RELATED_WORK.md)

The next discriminating test would measure whether a charged attempt to escape repeated agreement can rescue stalled agents without costing healthy missions. It needs a new, locked sample and the same mapper and axis baselines.
