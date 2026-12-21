# Paired score tables

C is the two-memory benefit rule. The local mapper is both L and B. R is receiver success. J gives equal weight to sender and receiver. Primary means give the first four conditions equal weight. A rescue is a win for the left policy alone, a loss is a win for its comparator alone. A tie includes joint failure as well as joint success.

Bounds use the fixed one-sided family procedure with 50,000 resamples. Every other contrast is descriptive. The method comparison includes stress, calibration and information controls. The two cohorts have the same model checkpoints and separate samples.

## Confirmation

14,336 unique courier deployments. 12,278 courier wins. 893 four-byte abstentions. 634,880 receiver trials across 20 methods. [Results](confirm-results.json) · [CSV](confirm-outcomes.csv) · [All rescues and losses](confirm-discordance.csv)

| Endpoint | Δ pp | One-sided lower pp | Percentile pp | Finite guard applied | Point floor pp | Strict bound pp | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Retained R | +2.8809 | +1.9043 | +1.9043 | no | +5.0000 | > 0.0000 | Miss |
| Primary J | +0.0509 | -0.2024 | -0.2024 | no | +3.0000 | > 0.0000 | Miss |
| Healthy R | -1.4893 | -2.1240 | -2.1240 | no | — | > -1.0000 | Miss |
| Random R | -1.2695 | -2.0752 | -2.0752 | no | — | > -2.0000 | Miss |
| Structured R | -2.2786 | -3.2552 | -3.2552 | no | — | > -2.0000 | Miss |
| Wall opened R | +1.0742 | +0.2441 | +0.2441 | no | — | > -2.0000 | Pass |

| Condition | Pairs | Units | Sender wins | C wins | L wins | Rescued | Tied | Lost | Δ R pp | Δ J pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retained | 4096 | 4096 | 3367 | 3462 | 3344 | 202 | 3810 | 84 | +2.8809 | +1.4404 |
| Random replacement | 4096 | 4096 | 3367 | 3299 | 3351 | 69 | 3906 | 121 | -1.2695 | -0.6348 |
| Structured replacement | 6144 | 768 | 5190 | 4606 | 4746 | 195 | 5614 | 335 | -2.2786 | -1.1393 |
| Wall opened | 4096 | 4096 | 3367 | 3447 | 3403 | 125 | 3890 | 81 | +1.0742 | +0.5371 |
| Healthy | 4096 | 4096 | 3721 | 3519 | 3580 | 29 | 3977 | 90 | -1.4893 | -0.7446 |
| Stale on healthy | 4096 | 4096 | 3367 | 3558 | 3564 | 32 | 4026 | 38 | -0.1465 | -0.0732 |
| One tick delay | 1024 | 1024 | 859 | 136 | 124 | 21 | 994 | 9 | +1.1719 | +0.5859 |
| Missing cells | 1024 | 1024 | 859 | 10 | 10 | 0 | 1024 | 0 | 0.0000 | 0.0000 |
| Intermittent flips | 1024 | 1024 | 859 | 168 | 174 | 11 | 996 | 17 | -0.5859 | -0.2930 |
| False walls | 1024 | 1024 | 859 | 142 | 142 | 10 | 1004 | 10 | 0.0000 | 0.0000 |
| Mid-mission swap | 1024 | 1024 | 859 | 832 | 822 | 37 | 960 | 27 | +0.9766 | +0.4883 |

### Timing and memory

Each cell compares the dual arm with the single arm. The interaction subtracts the delayed contrast from the immediate one. There is no extra test of significance for these rows.

| Condition | I rescued | I tied | I lost | I Δ pp | D rescued | D tied | D lost | D Δ pp | Interaction pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retained | 0 | 4096 | 0 | 0.0000 | 0 | 4096 | 0 | 0.0000 | 0.0000 |
| Random replacement | 47 | 4001 | 48 | -0.0244 | 0 | 4096 | 0 | 0.0000 | -0.0244 |
| Structured replacement | 63 | 6008 | 73 | -0.1628 | 36 | 6049 | 59 | -0.3743 | +0.2116 |
| Wall opened | 30 | 4035 | 31 | -0.0244 | 0 | 4096 | 0 | 0.0000 | -0.0244 |
| Healthy | 0 | 4096 | 0 | 0.0000 | 0 | 4096 | 0 | 0.0000 | 0.0000 |
| Stale on healthy | 46 | 4013 | 37 | +0.2197 | 0 | 4096 | 0 | 0.0000 | +0.2197 |
| One tick delay | 7 | 1008 | 9 | -0.1953 | 0 | 1024 | 0 | 0.0000 | -0.1953 |
| Missing cells | 2 | 1021 | 1 | +0.0977 | 0 | 1024 | 0 | 0.0000 | +0.0977 |
| Intermittent flips | 13 | 992 | 19 | -0.5859 | 0 | 1024 | 0 | 0.0000 | -0.5859 |
| False walls | 10 | 1004 | 10 | 0.0000 | 0 | 1024 | 0 | 0.0000 | 0.0000 |
| Mid-mission swap | 6 | 1011 | 7 | -0.0977 | 0 | 1024 | 0 | 0.0000 | -0.0977 |

### Methods in observed joint-score order

The prespecified comparator stays fixed regardless of this ordering. Clean input and true-mask arms have privileged information. Probes, calls and blocked commands include every condition, including stress tests. Calls are receiver forwards.

| Method | Role | Primary R | Primary J | C − arm J pp | Probes | Blocked commands | GRU calls | Wire B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| shuffled | Permuted labels | 81.7973% | 82.2835% | -0.3754 | 133 | 131461 | 1493147 | 126976 |
| axis | Axis probe | 81.7790% | 82.2744% | -0.3662 | 8074 | 133051 | 1496478 | 126976 |
| prior | Prior only | 81.7586% | 82.2642% | -0.3560 | 0 | 131686 | 1493539 | 126976 |
| linear | Fitted | 81.6569% | 82.2133% | -0.3052 | 4515 | 130651 | 1496315 | 126976 |
| benefit | C | 81.0465% | 81.9082% | 0.0000 | 4619 | 138735 | 1511338 | 126976 |
| empty | Four zero bytes | 80.9448% | 81.8573% | +0.0509 | 0 | 141244 | 1378013 | 126976 |
| mapper | L and B | 80.9448% | 81.8573% | +0.0509 | 0 | 141244 | 0 | 0 |
| ignorant | Blind probe | 80.6783% | 81.7240% | +0.1841 | 8336 | 138770 | 1520209 | 126976 |
| map_check | Checked map | 80.1432% | 81.4565% | +0.4517 | 0 | 169322 | 0 | 126976 |
| map_hint | Immediate map | 80.0924% | 81.4311% | +0.4771 | 0 | 177930 | 0 | 126976 |
| task_first | Task first | 79.0833% | 80.9265% | +0.9816 | 0 | 168947 | 1564601 | 126976 |
| D1 | Delayed single | 67.3726% | 75.0712% | +6.8370 | 0 | 163410 | 1478061 | 126976 |
| D2 | Delayed dual | 67.2791% | 75.0244% | +6.8837 | 0 | 163410 | 1969870 | 126976 |
| I1 | Immediate single | 61.1206% | 71.9452% | +9.9630 | 0 | 185101 | 1527458 | 126976 |
| I2 | Immediate dual | 61.0677% | 71.9187% | +9.9894 | 0 | 184497 | 2116017 | 126976 |
| clean | Clean reference | 61.0413% | 71.9055% | +10.0026 | 0 | 21037 | 1504802 | 0 |
| oracle | Privileged mask | 61.0413% | 71.9055% | +10.0026 | 0 | 45122 | 1525742 | 131072 |
| consistent | Mask filter | 56.5816% | 69.6757% | +12.2325 | 0 | 169882 | 1562985 | 0 |
| trust | Trust | 36.4400% | 59.6049% | +22.3033 | 0 | 418414 | 1673017 | 126976 |
| raw | Uncorrected | 13.7268% | 48.2483% | +33.6599 | 0 | 479962 | 1728714 | 0 |

### Layout and device strata

A layout slice can contain the same sensor identities as another layout slice. The full orientation comparison uses disjoint row and column identities.

| Stratum | Condition | Pairs | Units | C wins | L wins | Rescued | Tied | Lost | Δ R pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rect | Retained | 3072 | 3072 | 2713 | 2632 | 120 | 2913 | 39 | +2.6367 |
| rect | Random replacement | 3072 | 3072 | 2597 | 2641 | 41 | 2946 | 85 | -1.4323 |
| rect | Structured replacement | 5376 | 768 | 4171 | 4280 | 171 | 4925 | 280 | -2.0275 |
| rect | Wall opened | 3072 | 3072 | 2706 | 2678 | 71 | 2958 | 43 | +0.9115 |
| rect | Healthy | 3072 | 3072 | 2768 | 2790 | 13 | 3024 | 35 | -0.7161 |
| rect | Stale on healthy | 3072 | 3072 | 2761 | 2770 | 18 | 3027 | 27 | -0.2930 |
| rect | One tick delay | 768 | 768 | 134 | 120 | 21 | 740 | 7 | +1.8229 |
| rect | Missing cells | 768 | 768 | 10 | 10 | 0 | 768 | 0 | 0.0000 |
| rect | Intermittent flips | 768 | 768 | 159 | 160 | 11 | 745 | 12 | -0.1302 |
| rect | False walls | 768 | 768 | 133 | 130 | 10 | 751 | 7 | +0.3906 |
| rect | Mid-mission swap | 768 | 768 | 649 | 638 | 25 | 729 | 14 | +1.4323 |
| maze | Retained | 1024 | 1024 | 749 | 712 | 82 | 897 | 45 | +3.6133 |
| maze | Random replacement | 1024 | 1024 | 702 | 710 | 28 | 960 | 36 | -0.7812 |
| maze | Structured replacement | 768 | 768 | 435 | 466 | 24 | 689 | 55 | -4.0365 |
| maze | Wall opened | 1024 | 1024 | 741 | 725 | 54 | 932 | 38 | +1.5625 |
| maze | Healthy | 1024 | 1024 | 751 | 790 | 16 | 953 | 55 | -3.8086 |
| maze | Stale on healthy | 1024 | 1024 | 797 | 794 | 14 | 999 | 11 | +0.2930 |
| maze | One tick delay | 256 | 256 | 2 | 4 | 0 | 254 | 2 | -0.7812 |
| maze | Missing cells | 256 | 256 | 0 | 0 | 0 | 256 | 0 | 0.0000 |
| maze | Intermittent flips | 256 | 256 | 9 | 14 | 0 | 251 | 5 | -1.9531 |
| maze | False walls | 256 | 256 | 9 | 12 | 0 | 253 | 3 | -1.1719 |
| maze | Mid-mission swap | 256 | 256 | 183 | 184 | 12 | 231 | 13 | -0.3906 |
| row | Structured replacement | 2048 | 256 | 1499 | 1581 | 51 | 1864 | 133 | -4.0039 |
| column | Structured replacement | 4096 | 512 | 3107 | 3165 | 144 | 3750 | 202 | -1.4160 |

### Retention scenarios

Projected joint differences in points per mission. Each column allocates one source across the named number of recipients. Only single-recipient paired deployments were measured.

| Alternative | Retained | 1 recipient | 2 recipients | 4 recipients | 8 recipients |
|---|---:|---:|---:|---:|---:|
| random | 0% | -0.6348 | -0.8464 | -1.0156 | -1.1285 |
| random | 25% | -0.1160 | -0.1546 | -0.1855 | -0.2062 |
| random | 50% | +0.4028 | +0.5371 | +0.6445 | +0.7161 |
| random | 75% | +0.9216 | +1.2288 | +1.4746 | +1.6385 |
| random | 100% | +1.4404 | +1.9206 | +2.3047 | +2.5608 |
| structured | 0% | -1.1393 | -1.5191 | -1.8229 | -2.0255 |
| structured | 25% | -0.4944 | -0.6592 | -0.7910 | -0.8789 |
| structured | 50% | +0.1506 | +0.2007 | +0.2409 | +0.2677 |
| structured | 75% | +0.7955 | +1.0607 | +1.2728 | +1.4142 |
| structured | 100% | +1.4404 | +1.9206 | +2.3047 | +2.5608 |

## Separate internal replication

1,536 unique courier deployments. 1,305 courier wins. 90 four-byte abstentions. 25,984 receiver trials across 7 methods. [Results](replication-results.json) · [CSV](replication-outcomes.csv) · [All rescues and losses](replication-discordance.csv)

| Endpoint | Δ pp | One-sided lower pp | Percentile pp | Finite guard applied | Point floor pp | Strict bound pp | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Retained R | +2.7344 | -2.1561 | +0.1953 | yes | +5.0000 | > 0.0000 | Miss |
| Primary J | +0.0488 | -0.6836 | -0.6836 | no | +3.0000 | > 0.0000 | Miss |
| Healthy R | -0.9766 | -3.4949 | -2.3438 | yes | — | > -1.0000 | Miss |
| Random R | -1.7578 | -5.6817 | -3.9062 | yes | — | > -2.0000 | Miss |
| Structured R | -1.9531 | -5.6641 | -5.6641 | no | — | > -2.0000 | Miss |
| Wall opened R | +1.3672 | -3.0187 | -0.7812 | yes | — | > -2.0000 | Miss |

| Condition | Pairs | Units | Sender wins | C wins | L wins | Rescued | Tied | Lost | Δ R pp | Δ J pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retained | 512 | 512 | 408 | 436 | 422 | 22 | 482 | 8 | +2.7344 | +1.3672 |
| Random replacement | 512 | 512 | 408 | 405 | 414 | 5 | 493 | 14 | -1.7578 | -0.8789 |
| Structured replacement | 512 | 128 | 432 | 375 | 385 | 21 | 460 | 31 | -1.9531 | -0.9766 |
| Wall opened | 512 | 512 | 408 | 436 | 429 | 15 | 489 | 8 | +1.3672 | +0.6836 |
| Healthy | 512 | 512 | 465 | 430 | 435 | 1 | 505 | 6 | -0.9766 | -0.4883 |
| Stale on healthy | 512 | 512 | 408 | 438 | 439 | 4 | 503 | 5 | -0.1953 | -0.0977 |
| One tick delay | 128 | 128 | 108 | 28 | 27 | 1 | 127 | 0 | +0.7812 | +0.3906 |
| Missing cells | 128 | 128 | 108 | 0 | 0 | 0 | 128 | 0 | 0.0000 | 0.0000 |
| Intermittent flips | 128 | 128 | 108 | 24 | 21 | 4 | 123 | 1 | +2.3438 | +1.1719 |
| False walls | 128 | 128 | 108 | 26 | 24 | 3 | 124 | 1 | +1.5625 | +0.7812 |
| Mid-mission swap | 128 | 128 | 108 | 105 | 101 | 7 | 118 | 3 | +3.1250 | +1.5625 |

### Timing and memory

Each cell compares the dual arm with the single arm. The interaction subtracts the delayed contrast from the immediate one. There is no extra test of significance for these rows.

| Condition | I rescued | I tied | I lost | I Δ pp | D rescued | D tied | D lost | D Δ pp | Interaction pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Retained | 0 | 512 | 0 | 0.0000 | 0 | 512 | 0 | 0.0000 | 0.0000 |
| Random replacement | 4 | 503 | 5 | -0.1953 | 0 | 512 | 0 | 0.0000 | -0.1953 |
| Structured replacement | 9 | 494 | 9 | 0.0000 | 5 | 503 | 4 | +0.1953 | -0.1953 |
| Wall opened | 2 | 508 | 2 | 0.0000 | 0 | 512 | 0 | 0.0000 | 0.0000 |
| Healthy | 0 | 512 | 0 | 0.0000 | 0 | 512 | 0 | 0.0000 | 0.0000 |
| Stale on healthy | 5 | 504 | 3 | +0.3906 | 0 | 512 | 0 | 0.0000 | +0.3906 |
| One tick delay | 1 | 126 | 1 | 0.0000 | 0 | 128 | 0 | 0.0000 | 0.0000 |
| Missing cells | 0 | 128 | 0 | 0.0000 | 0 | 128 | 0 | 0.0000 | 0.0000 |
| Intermittent flips | 3 | 125 | 0 | +2.3438 | 0 | 128 | 0 | 0.0000 | +2.3438 |
| False walls | 1 | 123 | 4 | -2.3438 | 0 | 128 | 0 | 0.0000 | -2.3438 |
| Mid-mission swap | 2 | 126 | 0 | +1.5625 | 0 | 128 | 0 | 0.0000 | +1.5625 |

### Methods in observed joint-score order

The prespecified comparator stays fixed regardless of this ordering. Clean input and true-mask arms have privileged information. Probes, calls and blocked commands include every condition, including stress tests. Calls are receiver forwards.

| Method | Role | Primary R | Primary J | C − arm J pp | Probes | Blocked commands | GRU calls | Wire B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| benefit | C | 80.6641% | 80.7617% | 0.0000 | 526 | 16670 | 176004 | 14848 |
| mapper | L and B | 80.5664% | 80.7129% | +0.0488 | 0 | 16580 | 0 | 0 |
| map_check | Checked map | 79.6875% | 80.2734% | +0.4883 | 0 | 18832 | 0 | 14848 |
| D2 | Delayed dual | 67.9199% | 74.3896% | +6.3721 | 0 | 18682 | 230955 | 14848 |
| D1 | Delayed single | 67.8711% | 74.3652% | +6.3965 | 0 | 18681 | 172143 | 14848 |
| I1 | Immediate single | 62.7441% | 71.8018% | +8.9600 | 0 | 19951 | 177008 | 14848 |
| I2 | Immediate dual | 62.6953% | 71.7773% | +8.9844 | 0 | 19950 | 246302 | 14848 |

### Layout and device strata

A layout slice can contain the same sensor identities as another layout slice. The full orientation comparison uses disjoint row and column identities.

| Stratum | Condition | Pairs | Units | C wins | L wins | Rescued | Tied | Lost | Δ R pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rect | Retained | 384 | 384 | 337 | 330 | 11 | 369 | 4 | +1.8229 |
| rect | Random replacement | 384 | 384 | 317 | 324 | 4 | 369 | 11 | -1.8229 |
| rect | Structured replacement | 384 | 128 | 301 | 305 | 14 | 352 | 18 | -1.0417 |
| rect | Wall opened | 384 | 384 | 336 | 335 | 6 | 373 | 5 | +0.2604 |
| rect | Healthy | 384 | 384 | 344 | 346 | 1 | 380 | 3 | -0.5208 |
| rect | Stale on healthy | 384 | 384 | 337 | 336 | 4 | 377 | 3 | +0.2604 |
| rect | One tick delay | 96 | 96 | 26 | 25 | 1 | 95 | 0 | +1.0417 |
| rect | Missing cells | 96 | 96 | 0 | 0 | 0 | 96 | 0 | 0.0000 |
| rect | Intermittent flips | 96 | 96 | 22 | 19 | 4 | 91 | 1 | +3.1250 |
| rect | False walls | 96 | 96 | 23 | 21 | 3 | 92 | 1 | +2.0833 |
| rect | Mid-mission swap | 96 | 96 | 82 | 80 | 2 | 94 | 0 | +2.0833 |
| maze | Retained | 128 | 128 | 99 | 92 | 11 | 113 | 4 | +5.4688 |
| maze | Random replacement | 128 | 128 | 88 | 90 | 1 | 124 | 3 | -1.5625 |
| maze | Structured replacement | 128 | 128 | 74 | 80 | 7 | 108 | 13 | -4.6875 |
| maze | Wall opened | 128 | 128 | 100 | 94 | 9 | 116 | 3 | +4.6875 |
| maze | Healthy | 128 | 128 | 86 | 89 | 0 | 125 | 3 | -2.3438 |
| maze | Stale on healthy | 128 | 128 | 101 | 103 | 0 | 126 | 2 | -1.5625 |
| maze | One tick delay | 32 | 32 | 2 | 2 | 0 | 32 | 0 | 0.0000 |
| maze | Missing cells | 32 | 32 | 0 | 0 | 0 | 32 | 0 | 0.0000 |
| maze | Intermittent flips | 32 | 32 | 2 | 2 | 0 | 32 | 0 | 0.0000 |
| maze | False walls | 32 | 32 | 3 | 3 | 0 | 32 | 0 | 0.0000 |
| maze | Mid-mission swap | 32 | 32 | 23 | 21 | 5 | 24 | 3 | +6.2500 |
| row | Structured replacement | 128 | 32 | 88 | 95 | 4 | 113 | 11 | -5.4688 |
| column | Structured replacement | 384 | 96 | 287 | 290 | 17 | 347 | 20 | -0.7812 |

### Retention scenarios

Projected joint differences in points per mission. Each column allocates one source across the named number of recipients. Only single-recipient paired deployments were measured.

| Alternative | Retained | 1 recipient | 2 recipients | 4 recipients | 8 recipients |
|---|---:|---:|---:|---:|---:|
| random | 0% | -0.8789 | -1.1719 | -1.4062 | -1.5625 |
| random | 25% | -0.3174 | -0.4232 | -0.5078 | -0.5642 |
| random | 50% | +0.2441 | +0.3255 | +0.3906 | +0.4340 |
| random | 75% | +0.8057 | +1.0742 | +1.2891 | +1.4323 |
| random | 100% | +1.3672 | +1.8229 | +2.1875 | +2.4306 |
| structured | 0% | -0.9766 | -1.3021 | -1.5625 | -1.7361 |
| structured | 25% | -0.3906 | -0.5208 | -0.6250 | -0.6944 |
| structured | 50% | +0.1953 | +0.2604 | +0.3125 | +0.3472 |
| structured | 75% | +0.7812 | +1.0417 | +1.2500 | +1.3889 |
| structured | 100% | +1.3672 | +1.8229 | +2.1875 | +2.4306 |
