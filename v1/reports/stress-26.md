# Legacy stress case 26

Source 75110027 → target 85220027. Courier win 0, packet 080a4003. All 56 recorded outcome fields agree.

PICO command order is N, S, W, E. Coordinates and collisions below are for audit only.

| Sensor and policy | Win | Steps | Pickups | Blocked | Rejection tick |
|---|---:|---:|---:|---:|---:|
| same_self | 0 | 60 | 0 | 59 | -1 |
| same_self_L | 0 | 60 | 0 | 59 | -1 |
| same_trust | 1 | 21 | 5 | 0 | -1 |
| same_revoke | 1 | 21 | 5 | 0 | -1 |
| same_verify | 1 | 23 | 5 | 0 | -1 |
| changed_self | 1 | 21 | 5 | 0 | -1 |
| changed_self_L | 1 | 24 | 5 | 1 | -1 |
| changed_trust | 0 | 60 | 0 | 60 | -1 |
| changed_revoke | 0 | 60 | 0 | 60 | -1 |
| changed_verify | 1 | 21 | 5 | 0 | 1 |

## same_self

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 049689d | — | S → S | uncalibrated local | [10, 10] | 0 | 0 |
| 1 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 2 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 3 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 4 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 5 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 6 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 7 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 8 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 9 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 10 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 11 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 12 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 13 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 14 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 15 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 16 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 17 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 18 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 19 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 20 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 21 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 22 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 23 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 24 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 25 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 26 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 27 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 28 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 29 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 30 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 31 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 32 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 33 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 34 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 35 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 36 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 37 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 38 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 39 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 40 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 41 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 42 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 43 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 44 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 45 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 46 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 47 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 48 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 49 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 50 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 51 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 52 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 53 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 54 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 55 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 56 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 57 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 58 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 59 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |

## same_self_L

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 049689d | — | S → E | scheduled east | [9, 10] | 1 | 0 |
| 1 | 049689d | — | S → S | scheduled south | [10, 10] | 0 | 0 |
| 2 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 3 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 4 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 5 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 6 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 7 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 8 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 9 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 10 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 11 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 12 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 13 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 14 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 15 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 16 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 17 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 18 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 19 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 20 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 21 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 22 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 23 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 24 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 25 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 26 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 27 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 28 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 29 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 30 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 31 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 32 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 33 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 34 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 35 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 36 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 37 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 38 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 39 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 40 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 41 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 42 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 43 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 44 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 45 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 46 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 47 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 48 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 49 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 50 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 51 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 52 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 53 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 54 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 55 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 56 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 57 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 58 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |
| 59 | 0b8411c | — | W → W | uncalibrated local | [10, 10] | 1 | 0 |

## same_trust

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 049689d | — | W → W | use hint, no informative translation | [9, 9] | 0 | 0 |
| 1 | 1424b02 | — | N → N | use hint, translated overlap agrees | [8, 9] | 0 | 0 |
| 2 | 1082b4c | 1400a08 | W → W | use hint, translated overlap agrees | [8, 8] | 0 | 1 |
| 3 | 1c04c81 | 1400a08 | S → S | use hint, translated overlap agrees | [9, 8] | 0 | 1 |
| 4 | 144083c | 1400a08 | S → S | use hint, translated overlap agrees | [10, 8] | 0 | 1 |
| 5 | 0b02a19 | 1400a08 | W → W | use hint, translated overlap agrees | [10, 7] | 0 | 1 |
| 6 | 0b0ca0a | 1400a08 | W → W | use hint, translated overlap agrees | [10, 6] | 0 | 1 |
| 7 | 0b10a2d | 1400a08 | W → W | use hint, translated overlap agrees | [10, 5] | 0 | 1 |
| 8 | 0b20a63 | 1400a08 | N → N | use hint, translated overlap agrees | [9, 5] | 0 | 1 |
| 9 | 100076a | 1400a08 | N → N | use hint, translated overlap agrees | [8, 5] | 0 | 1 |
| 10 | 141a644 | 1400a08 | N → N | use hint, translated overlap agrees | [7, 5] | 0 | 2 |
| 11 | 1758388 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 6] | 0 | 2 |
| 12 | 152cec8 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 7] | 0 | 2 |
| 13 | 1412868 | 1400a08 | N → N | use hint, translated overlap agrees | [6, 7] | 0 | 2 |
| 14 | 164460a | 1400a08 | N → N | use hint, translated overlap agrees | [5, 7] | 0 | 2 |
| 15 | 1c98a58 | 1400a08 | N → N | use hint, translated overlap agrees | [4, 7] | 0 | 2 |
| 16 | 0700008 | 1400a08 | N → N | use hint, translated overlap agrees | [3, 7] | 0 | 3 |
| 17 | 1414a0a | 1400a08 | E → E | use hint, translated overlap agrees | [3, 8] | 0 | 4 |
| 18 | 048aa09 | 1400a08 | S → S | use hint, translated overlap agrees | [4, 8] | 0 | 4 |
| 19 | 1d84f08 | 1400a08 | S → S | use hint, translated overlap agrees | [5, 8] | 0 | 4 |
| 20 | 004c820 | 1400a08 | E → E | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## same_revoke

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 049689d | — | W → W | use hint, no informative translation | [9, 9] | 0 | 0 |
| 1 | 1424b02 | — | N → N | use hint, translated overlap agrees | [8, 9] | 0 | 0 |
| 2 | 1082b4c | 1400a08 | W → W | use hint, translated overlap agrees | [8, 8] | 0 | 1 |
| 3 | 1c04c81 | 1400a08 | S → S | use hint, translated overlap agrees | [9, 8] | 0 | 1 |
| 4 | 144083c | 1400a08 | S → S | use hint, translated overlap agrees | [10, 8] | 0 | 1 |
| 5 | 0b02a19 | 1400a08 | W → W | use hint, translated overlap agrees | [10, 7] | 0 | 1 |
| 6 | 0b0ca0a | 1400a08 | W → W | use hint, translated overlap agrees | [10, 6] | 0 | 1 |
| 7 | 0b10a2d | 1400a08 | W → W | use hint, translated overlap agrees | [10, 5] | 0 | 1 |
| 8 | 0b20a63 | 1400a08 | N → N | use hint, translated overlap agrees | [9, 5] | 0 | 1 |
| 9 | 100076a | 1400a08 | N → N | use hint, translated overlap agrees | [8, 5] | 0 | 1 |
| 10 | 141a644 | 1400a08 | N → N | use hint, translated overlap agrees | [7, 5] | 0 | 2 |
| 11 | 1758388 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 6] | 0 | 2 |
| 12 | 152cec8 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 7] | 0 | 2 |
| 13 | 1412868 | 1400a08 | N → N | use hint, translated overlap agrees | [6, 7] | 0 | 2 |
| 14 | 164460a | 1400a08 | N → N | use hint, translated overlap agrees | [5, 7] | 0 | 2 |
| 15 | 1c98a58 | 1400a08 | N → N | use hint, translated overlap agrees | [4, 7] | 0 | 2 |
| 16 | 0700008 | 1400a08 | N → N | use hint, translated overlap agrees | [3, 7] | 0 | 3 |
| 17 | 1414a0a | 1400a08 | E → E | use hint, translated overlap agrees | [3, 8] | 0 | 4 |
| 18 | 048aa09 | 1400a08 | S → S | use hint, translated overlap agrees | [4, 8] | 0 | 4 |
| 19 | 1d84f08 | 1400a08 | S → S | use hint, translated overlap agrees | [5, 8] | 0 | 4 |
| 20 | 004c820 | 1400a08 | E → E | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## same_verify

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 049689d | — | S → S | wait for translation | [10, 10] | 0 | 0 |
| 1 | 0b8411c | — | N → N | use hint, translated overlap agrees | [9, 10] | 0 | 0 |
| 2 | 049689d | — | W → W | use hint, translated overlap agrees | [9, 9] | 0 | 0 |
| 3 | 1424b02 | 1400a08 | N → N | use hint, translated overlap agrees | [8, 9] | 0 | 0 |
| 4 | 1082b4c | 1400a08 | W → W | use hint, translated overlap agrees | [8, 8] | 0 | 1 |
| 5 | 1c04c81 | 1400a08 | S → S | use hint, translated overlap agrees | [9, 8] | 0 | 1 |
| 6 | 144083c | 1400a08 | S → S | use hint, translated overlap agrees | [10, 8] | 0 | 1 |
| 7 | 0b02a19 | 1400a08 | W → W | use hint, translated overlap agrees | [10, 7] | 0 | 1 |
| 8 | 0b0ca0a | 1400a08 | W → W | use hint, translated overlap agrees | [10, 6] | 0 | 1 |
| 9 | 0b10a2d | 1400a08 | W → W | use hint, translated overlap agrees | [10, 5] | 0 | 1 |
| 10 | 0b20a63 | 1400a08 | N → N | use hint, translated overlap agrees | [9, 5] | 0 | 1 |
| 11 | 100076a | 1400a08 | N → N | use hint, translated overlap agrees | [8, 5] | 0 | 1 |
| 12 | 141a644 | 1400a08 | N → N | use hint, translated overlap agrees | [7, 5] | 0 | 2 |
| 13 | 1758388 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 6] | 0 | 2 |
| 14 | 152cec8 | 1400a08 | E → E | use hint, translated overlap agrees | [7, 7] | 0 | 2 |
| 15 | 1412868 | 1400a08 | N → N | use hint, translated overlap agrees | [6, 7] | 0 | 2 |
| 16 | 164460a | 1400a08 | N → N | use hint, translated overlap agrees | [5, 7] | 0 | 2 |
| 17 | 1c98a58 | 1400a08 | N → N | use hint, translated overlap agrees | [4, 7] | 0 | 2 |
| 18 | 0700008 | 1400a08 | N → N | use hint, translated overlap agrees | [3, 7] | 0 | 3 |
| 19 | 1414a0a | 1400a08 | E → E | use hint, translated overlap agrees | [3, 8] | 0 | 4 |
| 20 | 048aa09 | 1400a08 | S → S | use hint, translated overlap agrees | [4, 8] | 0 | 4 |
| 21 | 1d84f08 | 1400a08 | S → S | use hint, translated overlap agrees | [5, 8] | 0 | 4 |
| 22 | 004c820 | 1400a08 | E → E | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## changed_self

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 1298297 | — | W → W | uncalibrated local | [9, 9] | 0 | 0 |
| 1 | 022a108 | — | N → N | uncalibrated local | [8, 9] | 0 | 0 |
| 2 | 068c146 | 020e002 | W → W | local mask identified | [8, 8] | 0 | 1 |
| 3 | 0a0a68b | 020e002 | S → S | local mask identified | [9, 8] | 0 | 1 |
| 4 | 024e236 | 020e002 | S → S | local mask identified | [10, 8] | 0 | 1 |
| 5 | 1d0c013 | 020e002 | W → W | local mask identified | [10, 7] | 0 | 1 |
| 6 | 1d02000 | 020e002 | W → W | local mask identified | [10, 6] | 0 | 1 |
| 7 | 1d1e027 | 020e002 | W → W | local mask identified | [10, 5] | 0 | 1 |
| 8 | 1d2e069 | 020e002 | N → N | local mask identified | [9, 5] | 0 | 1 |
| 9 | 060ed60 | 020e002 | N → N | local mask identified | [8, 5] | 0 | 1 |
| 10 | 0214c4e | 020e002 | N → N | local mask identified | [7, 5] | 0 | 2 |
| 11 | 0156982 | 020e002 | E → E | local mask identified | [7, 6] | 0 | 2 |
| 12 | 03224c2 | 020e002 | E → E | local mask identified | [7, 7] | 0 | 2 |
| 13 | 021c262 | 020e002 | N → N | local mask identified | [6, 7] | 0 | 2 |
| 14 | 004ac00 | 020e002 | N → N | local mask identified | [5, 7] | 0 | 2 |
| 15 | 0a96052 | 020e002 | N → N | local mask identified | [4, 7] | 0 | 2 |
| 16 | 110ea02 | 020e002 | N → N | local mask identified | [3, 7] | 0 | 3 |
| 17 | 021a000 | 020e002 | E → E | local mask identified | [3, 8] | 0 | 4 |
| 18 | 1284003 | 020e002 | S → S | local mask identified | [4, 8] | 0 | 4 |
| 19 | 0b8a502 | 020e002 | S → S | local mask identified | [5, 8] | 0 | 4 |
| 20 | 164222a | 020e002 | E → E | local mask identified | [5, 9] | 0 | 5 |

## changed_self_L

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 1298297 | — | W → E | scheduled east | [9, 10] | 1 | 0 |
| 1 | 1298297 | — | W → S | scheduled south | [10, 10] | 0 | 0 |
| 2 | 1d8ab16 | — | N → N | uncalibrated local | [9, 10] | 0 | 0 |
| 3 | 1298297 | — | W → W | uncalibrated local | [9, 9] | 0 | 0 |
| 4 | 022a108 | 020e002 | N → N | local mask identified | [8, 9] | 0 | 0 |
| 5 | 068c146 | 020e002 | W → W | local mask identified | [8, 8] | 0 | 1 |
| 6 | 0a0a68b | 020e002 | S → S | local mask identified | [9, 8] | 0 | 1 |
| 7 | 024e236 | 020e002 | S → S | local mask identified | [10, 8] | 0 | 1 |
| 8 | 1d0c013 | 020e002 | W → W | local mask identified | [10, 7] | 0 | 1 |
| 9 | 1d02000 | 020e002 | W → W | local mask identified | [10, 6] | 0 | 1 |
| 10 | 1d1e027 | 020e002 | W → W | local mask identified | [10, 5] | 0 | 1 |
| 11 | 1d2e069 | 020e002 | N → N | local mask identified | [9, 5] | 0 | 1 |
| 12 | 060ed60 | 020e002 | N → N | local mask identified | [8, 5] | 0 | 1 |
| 13 | 0214c4e | 020e002 | N → N | local mask identified | [7, 5] | 0 | 2 |
| 14 | 0156982 | 020e002 | E → E | local mask identified | [7, 6] | 0 | 2 |
| 15 | 03224c2 | 020e002 | E → E | local mask identified | [7, 7] | 0 | 2 |
| 16 | 021c262 | 020e002 | N → N | local mask identified | [6, 7] | 0 | 2 |
| 17 | 004ac00 | 020e002 | N → N | local mask identified | [5, 7] | 0 | 2 |
| 18 | 0a96052 | 020e002 | N → N | local mask identified | [4, 7] | 0 | 2 |
| 19 | 110ea02 | 020e002 | N → N | local mask identified | [3, 7] | 0 | 3 |
| 20 | 021a000 | 020e002 | E → E | local mask identified | [3, 8] | 0 | 4 |
| 21 | 1284003 | 020e002 | S → S | local mask identified | [4, 8] | 0 | 4 |
| 22 | 0b8a502 | 020e002 | S → S | local mask identified | [5, 8] | 0 | 4 |
| 23 | 164222a | 020e002 | E → E | local mask identified | [5, 9] | 0 | 5 |

## changed_trust

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 1 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 2 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 3 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 4 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 5 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 6 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 7 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 8 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 9 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 10 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 11 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 12 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 13 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 14 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 15 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 16 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 17 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 18 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 19 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 20 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 21 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 22 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 23 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 24 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 25 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 26 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 27 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 28 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 29 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 30 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 31 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 32 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 33 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 34 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 35 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 36 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 37 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 38 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 39 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 40 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 41 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 42 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 43 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 44 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 45 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 46 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 47 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 48 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 49 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 50 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 51 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 52 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 53 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 54 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 55 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 56 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 57 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 58 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 59 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |

## changed_revoke

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 1 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 2 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 3 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 4 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 5 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 6 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 7 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 8 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 9 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 10 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 11 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 12 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 13 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 14 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 15 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 16 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 17 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 18 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 19 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 20 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 21 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 22 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 23 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 24 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 25 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 26 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 27 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 28 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 29 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 30 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 31 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 32 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 33 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 34 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 35 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 36 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 37 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 38 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 39 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 40 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 41 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 42 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 43 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 44 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 45 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 46 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 47 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 48 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 49 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 50 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 51 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 52 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 53 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 54 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 55 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 56 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 57 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 58 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |
| 59 | 1298297 | — | E → E | use hint, no informative translation | [9, 10] | 1 | 0 |

## changed_verify

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 1298297 | — | W → W | wait for translation | [9, 9] | 0 | 0 |
| 1 | 022a108 | — | N → N | reject on contradiction | [8, 9] | 0 | 0 |
| 2 | 068c146 | 020e002 | W → W | local mask identified | [8, 8] | 0 | 1 |
| 3 | 0a0a68b | 020e002 | S → S | local mask identified | [9, 8] | 0 | 1 |
| 4 | 024e236 | 020e002 | S → S | local mask identified | [10, 8] | 0 | 1 |
| 5 | 1d0c013 | 020e002 | W → W | local mask identified | [10, 7] | 0 | 1 |
| 6 | 1d02000 | 020e002 | W → W | local mask identified | [10, 6] | 0 | 1 |
| 7 | 1d1e027 | 020e002 | W → W | local mask identified | [10, 5] | 0 | 1 |
| 8 | 1d2e069 | 020e002 | N → N | local mask identified | [9, 5] | 0 | 1 |
| 9 | 060ed60 | 020e002 | N → N | local mask identified | [8, 5] | 0 | 1 |
| 10 | 0214c4e | 020e002 | N → N | local mask identified | [7, 5] | 0 | 2 |
| 11 | 0156982 | 020e002 | E → E | local mask identified | [7, 6] | 0 | 2 |
| 12 | 03224c2 | 020e002 | E → E | local mask identified | [7, 7] | 0 | 2 |
| 13 | 021c262 | 020e002 | N → N | local mask identified | [6, 7] | 0 | 2 |
| 14 | 004ac00 | 020e002 | N → N | local mask identified | [5, 7] | 0 | 2 |
| 15 | 0a96052 | 020e002 | N → N | local mask identified | [4, 7] | 0 | 2 |
| 16 | 110ea02 | 020e002 | N → N | local mask identified | [3, 7] | 0 | 3 |
| 17 | 021a000 | 020e002 | E → E | local mask identified | [3, 8] | 0 | 4 |
| 18 | 1284003 | 020e002 | S → S | local mask identified | [4, 8] | 0 | 4 |
| 19 | 0b8a502 | 020e002 | S → S | local mask identified | [5, 8] | 0 | 4 |
| 20 | 164222a | 020e002 | E → E | local mask identified | [5, 9] | 0 | 5 |
