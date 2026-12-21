# Legacy twins case 19

Source 76110020 → target 86220020. Courier win 1, packet 92030002. All 38 recorded outcome fields agree.

PICO command order is N, S, W, E. Coordinates and collisions below are for audit only.

| Sensor and policy | Win | Steps | Pickups | Blocked | Rejection tick |
|---|---:|---:|---:|---:|---:|
| same_self_L | 0 | 60 | 0 | 57 | -1 |
| same_trust | 1 | 33 | 5 | 0 | -1 |
| same_revoke | 1 | 33 | 5 | 0 | -1 |
| same_verify | 1 | 39 | 5 | 0 | -1 |
| same_bridge | 1 | 45 | 5 | 0 | -1 |
| changed_self_L | 1 | 42 | 5 | 1 | -1 |
| changed_trust | 0 | 60 | 0 | 59 | -1 |
| changed_revoke | 0 | 60 | 0 | 59 | -1 |
| changed_verify | 1 | 41 | 5 | 0 | 1 |
| changed_bridge | 0 | 60 | 0 | 57 | -1 |

## same_self_L

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 04443d2 | — | W → E | scheduled east | [6, 6] | 0 | 0 |
| 1 | 02223b2 | — | W → S | scheduled south | [6, 6] | 1 | 0 |
| 2 | 02223b2 | — | W → W | uncalibrated local | [6, 5] | 0 | 0 |
| 3 | 04443d2 | — | W → W | uncalibrated local | [6, 4] | 0 | 0 |
| 4 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 5 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 6 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 7 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 8 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 9 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 10 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 11 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 12 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 13 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 14 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 15 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 16 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 17 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 18 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 19 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 20 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 21 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 22 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 23 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 24 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 25 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 26 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 27 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 28 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 29 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 30 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 31 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 32 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 33 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 34 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 35 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 36 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 37 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 38 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 39 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 40 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 41 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 42 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 43 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 44 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 45 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 46 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 47 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 48 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 49 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 50 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 51 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 52 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 53 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 54 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 55 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 56 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 57 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 58 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |
| 59 | 0888712 | — | N → N | uncalibrated local | [6, 4] | 1 | 0 |

## same_trust

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 04443d2 | — | N → N | use hint, no informative translation | [5, 5] | 0 | 0 |
| 1 | 0880b9a | — | N → N | use hint, translated overlap agrees | [4, 5] | 0 | 0 |
| 2 | 1010293 | — | W → W | use hint, translated overlap agrees | [4, 4] | 0 | 0 |
| 3 | 0120190 | 0000392 | W → W | use hint, translated overlap agrees | [4, 3] | 0 | 0 |
| 4 | 02403b6 | 0000392 | S → S | use hint, translated overlap agrees | [5, 3] | 0 | 1 |
| 5 | 0212393 | 0000392 | S → S | use hint, translated overlap agrees | [6, 3] | 0 | 1 |
| 6 | 1010a92 | 0000392 | S → S | use hint, translated overlap agrees | [7, 3] | 0 | 1 |
| 7 | 1080bda | 0000392 | S → S | use hint, translated overlap agrees | [8, 3] | 0 | 1 |
| 8 | 00843d0 | 0000392 | S → S | use hint, translated overlap agrees | [9, 3] | 0 | 2 |
| 9 | 0004190 | 0000392 | S → S | use hint, translated overlap agrees | [10, 3] | 0 | 2 |
| 10 | 1f00182 | 0000392 | W → W | use hint, translated overlap agrees | [10, 2] | 0 | 3 |
| 11 | 1f087b3 | 0000392 | N → N | use hint, translated overlap agrees | [9, 2] | 0 | 3 |
| 12 | 01087b7 | 0000392 | N → N | use hint, translated overlap agrees | [8, 2] | 0 | 3 |
| 13 | 0108737 | 0000392 | E → E | use hint, translated overlap agrees | [8, 3] | 0 | 3 |
| 14 | 00843d0 | 0000392 | N → N | use hint, translated overlap agrees | [7, 3] | 0 | 3 |
| 15 | 1080bda | 0000392 | N → N | use hint, translated overlap agrees | [6, 3] | 0 | 3 |
| 16 | 1010a92 | 0000392 | N → N | use hint, translated overlap agrees | [5, 3] | 0 | 3 |
| 17 | 0212393 | 0000392 | N → N | use hint, translated overlap agrees | [4, 3] | 0 | 3 |
| 18 | 02403b6 | 0000392 | N → N | use hint, translated overlap agrees | [3, 3] | 0 | 3 |
| 19 | 0800717 | 0000392 | W → W | use hint, translated overlap agrees | [3, 2] | 0 | 3 |
| 20 | 1108eb9 | 0000392 | N → N | use hint, translated overlap agrees | [2, 2] | 0 | 4 |
| 21 | 011a6ed | 0000392 | S → S | use hint, translated overlap agrees | [3, 2] | 0 | 4 |
| 22 | 1108eb9 | 0000392 | S → S | use hint, translated overlap agrees | [4, 2] | 0 | 4 |
| 23 | 05887fb | 0000392 | S → S | use hint, translated overlap agrees | [5, 2] | 0 | 4 |
| 24 | 052c7b1 | 0000392 | N → N | use hint, translated overlap agrees | [4, 2] | 0 | 4 |
| 25 | 05887fb | 0000392 | E → E | use hint, translated overlap agrees | [4, 3] | 0 | 4 |
| 26 | 02403b6 | 0000392 | E → E | use hint, translated overlap agrees | [4, 4] | 0 | 4 |
| 27 | 0120190 | 0000392 | E → E | use hint, translated overlap agrees | [4, 5] | 0 | 4 |
| 28 | 1010293 | 0000392 | S → S | use hint, translated overlap agrees | [5, 5] | 0 | 4 |
| 29 | 0880b9a | 0000392 | E → E | use hint, translated overlap agrees | [5, 6] | 0 | 4 |
| 30 | 0440786 | 0000392 | E → E | use hint, translated overlap agrees | [5, 7] | 0 | 4 |
| 31 | 0220398 | 0000392 | E → E | use hint, translated overlap agrees | [5, 8] | 0 | 4 |
| 32 | 1110397 | 0000392 | E → E | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## same_revoke

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 04443d2 | — | N → N | use hint, no informative translation | [5, 5] | 0 | 0 |
| 1 | 0880b9a | — | N → N | use hint, translated overlap agrees | [4, 5] | 0 | 0 |
| 2 | 1010293 | — | W → W | use hint, translated overlap agrees | [4, 4] | 0 | 0 |
| 3 | 0120190 | 0000392 | W → W | use hint, translated overlap agrees | [4, 3] | 0 | 0 |
| 4 | 02403b6 | 0000392 | S → S | use hint, translated overlap agrees | [5, 3] | 0 | 1 |
| 5 | 0212393 | 0000392 | S → S | use hint, translated overlap agrees | [6, 3] | 0 | 1 |
| 6 | 1010a92 | 0000392 | S → S | use hint, translated overlap agrees | [7, 3] | 0 | 1 |
| 7 | 1080bda | 0000392 | S → S | use hint, translated overlap agrees | [8, 3] | 0 | 1 |
| 8 | 00843d0 | 0000392 | S → S | use hint, translated overlap agrees | [9, 3] | 0 | 2 |
| 9 | 0004190 | 0000392 | S → S | use hint, translated overlap agrees | [10, 3] | 0 | 2 |
| 10 | 1f00182 | 0000392 | W → W | use hint, translated overlap agrees | [10, 2] | 0 | 3 |
| 11 | 1f087b3 | 0000392 | N → N | use hint, translated overlap agrees | [9, 2] | 0 | 3 |
| 12 | 01087b7 | 0000392 | N → N | use hint, translated overlap agrees | [8, 2] | 0 | 3 |
| 13 | 0108737 | 0000392 | E → E | use hint, translated overlap agrees | [8, 3] | 0 | 3 |
| 14 | 00843d0 | 0000392 | N → N | use hint, translated overlap agrees | [7, 3] | 0 | 3 |
| 15 | 1080bda | 0000392 | N → N | use hint, translated overlap agrees | [6, 3] | 0 | 3 |
| 16 | 1010a92 | 0000392 | N → N | use hint, translated overlap agrees | [5, 3] | 0 | 3 |
| 17 | 0212393 | 0000392 | N → N | use hint, translated overlap agrees | [4, 3] | 0 | 3 |
| 18 | 02403b6 | 0000392 | N → N | use hint, translated overlap agrees | [3, 3] | 0 | 3 |
| 19 | 0800717 | 0000392 | W → W | use hint, translated overlap agrees | [3, 2] | 0 | 3 |
| 20 | 1108eb9 | 0000392 | N → N | use hint, translated overlap agrees | [2, 2] | 0 | 4 |
| 21 | 011a6ed | 0000392 | S → S | use hint, translated overlap agrees | [3, 2] | 0 | 4 |
| 22 | 1108eb9 | 0000392 | S → S | use hint, translated overlap agrees | [4, 2] | 0 | 4 |
| 23 | 05887fb | 0000392 | S → S | use hint, translated overlap agrees | [5, 2] | 0 | 4 |
| 24 | 052c7b1 | 0000392 | N → N | use hint, translated overlap agrees | [4, 2] | 0 | 4 |
| 25 | 05887fb | 0000392 | E → E | use hint, translated overlap agrees | [4, 3] | 0 | 4 |
| 26 | 02403b6 | 0000392 | E → E | use hint, translated overlap agrees | [4, 4] | 0 | 4 |
| 27 | 0120190 | 0000392 | E → E | use hint, translated overlap agrees | [4, 5] | 0 | 4 |
| 28 | 1010293 | 0000392 | S → S | use hint, translated overlap agrees | [5, 5] | 0 | 4 |
| 29 | 0880b9a | 0000392 | E → E | use hint, translated overlap agrees | [5, 6] | 0 | 4 |
| 30 | 0440786 | 0000392 | E → E | use hint, translated overlap agrees | [5, 7] | 0 | 4 |
| 31 | 0220398 | 0000392 | E → E | use hint, translated overlap agrees | [5, 8] | 0 | 4 |
| 32 | 1110397 | 0000392 | E → E | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## same_verify

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 04443d2 | — | W → W | wait for translation | [6, 4] | 0 | 0 |
| 1 | 0888712 | — | W → W | use hint, translated overlap agrees | [6, 3] | 0 | 0 |
| 2 | 1010a92 | — | N → N | use hint, translated overlap agrees | [5, 3] | 0 | 1 |
| 3 | 0212393 | 0000392 | N → N | use hint, translated overlap agrees | [4, 3] | 0 | 1 |
| 4 | 02403b6 | 0000392 | N → N | use hint, translated overlap agrees | [3, 3] | 0 | 1 |
| 5 | 0800717 | 0000392 | W → W | use hint, translated overlap agrees | [3, 2] | 0 | 1 |
| 6 | 1108eb9 | 0000392 | N → N | use hint, translated overlap agrees | [2, 2] | 0 | 2 |
| 7 | 011a6ed | 0000392 | S → S | use hint, translated overlap agrees | [3, 2] | 0 | 2 |
| 8 | 1108eb9 | 0000392 | S → S | use hint, translated overlap agrees | [4, 2] | 0 | 2 |
| 9 | 05887fb | 0000392 | S → S | use hint, translated overlap agrees | [5, 2] | 0 | 2 |
| 10 | 052c7b1 | 0000392 | W → W | use hint, translated overlap agrees | [5, 1] | 0 | 2 |
| 11 | 0b58ff5 | 0000392 | S → S | use hint, translated overlap agrees | [6, 1] | 0 | 2 |
| 12 | 035aff1 | 0000392 | S → S | use hint, translated overlap agrees | [7, 1] | 0 | 2 |
| 13 | 031aef1 | 0000392 | S → S | use hint, translated overlap agrees | [8, 1] | 0 | 2 |
| 14 | 0318ef9 | 0000392 | S → S | use hint, translated overlap agrees | [9, 1] | 0 | 2 |
| 15 | 0318ff9 | 0000392 | S → S | use hint, translated overlap agrees | [10, 1] | 0 | 2 |
| 16 | 1f18ff1 | 0000392 | E → E | use hint, translated overlap agrees | [10, 2] | 0 | 3 |
| 17 | 1f087b3 | 0000392 | N → N | use hint, translated overlap agrees | [9, 2] | 0 | 3 |
| 18 | 01087b7 | 0000392 | E → E | use hint, translated overlap agrees | [9, 3] | 0 | 4 |
| 19 | 0004190 | 0000392 | N → N | use hint, translated overlap agrees | [8, 3] | 0 | 4 |
| 20 | 00843d0 | 0000392 | N → N | use hint, translated overlap agrees | [7, 3] | 0 | 4 |
| 21 | 1080bda | 0000392 | N → N | use hint, translated overlap agrees | [6, 3] | 0 | 4 |
| 22 | 1010a92 | 0000392 | N → N | use hint, translated overlap agrees | [5, 3] | 0 | 4 |
| 23 | 0212393 | 0000392 | N → N | use hint, translated overlap agrees | [4, 3] | 0 | 4 |
| 24 | 02403b6 | 0000392 | E → E | use hint, translated overlap agrees | [4, 4] | 0 | 4 |
| 25 | 0120190 | 0000392 | N → N | use hint, translated overlap agrees | [3, 4] | 0 | 4 |
| 26 | 04043d0 | 0000392 | N → N | use hint, translated overlap agrees | [2, 4] | 0 | 4 |
| 27 | 0080bcd | 0000392 | E → E | use hint, translated overlap agrees | [2, 5] | 0 | 4 |
| 28 | 00407ad | 0000392 | E → E | use hint, translated overlap agrees | [2, 6] | 0 | 4 |
| 29 | 00a438d | 0000392 | N → N | use hint, translated overlap agrees | [1, 6] | 0 | 4 |
| 30 | 148006d | 0000392 | E → E | use hint, translated overlap agrees | [1, 7] | 0 | 4 |
| 31 | 0a4006d | 0000392 | E → E | use hint, translated overlap agrees | [1, 8] | 0 | 4 |
| 32 | 05a006d | 0000392 | E → E | use hint, translated overlap agrees | [1, 9] | 0 | 4 |
| 33 | 12d006d | 0000392 | E → E | use hint, translated overlap agrees | [1, 10] | 0 | 4 |
| 34 | 19ec06d | 0000392 | W → W | use hint, translated overlap agrees | [1, 9] | 0 | 4 |
| 35 | 12d006d | 0000392 | S → S | use hint, translated overlap agrees | [2, 9] | 0 | 4 |
| 36 | 0096b8d | 0000392 | S → S | use hint, translated overlap agrees | [3, 9] | 0 | 4 |
| 37 | 00048d2 | 0000392 | S → S | use hint, translated overlap agrees | [4, 9] | 0 | 4 |
| 38 | 01001c8 | 0000392 | S → S | use hint, translated overlap agrees | [5, 9] | 0 | 5 |

## same_bridge

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 04443d2 | — | W → E | scheduled east | [6, 6] | 0 | 0 |
| 1 | 02223b2 | — | N → N | east check accepted, locked | [5, 6] | 0 | 0 |
| 2 | 0440786 | 0000392 | N → N | east check accepted, locked | [4, 6] | 0 | 0 |
| 3 | 0808102 | 0000392 | W → W | east check accepted, locked | [4, 5] | 0 | 0 |
| 4 | 1010293 | 0000392 | W → W | east check accepted, locked | [4, 4] | 0 | 0 |
| 5 | 0120190 | 0000392 | W → W | east check accepted, locked | [4, 3] | 0 | 0 |
| 6 | 02403b6 | 0000392 | S → S | east check accepted, locked | [5, 3] | 0 | 1 |
| 7 | 0212393 | 0000392 | S → S | east check accepted, locked | [6, 3] | 0 | 1 |
| 8 | 1010a92 | 0000392 | N → N | east check accepted, locked | [5, 3] | 0 | 1 |
| 9 | 0212393 | 0000392 | W → W | east check accepted, locked | [5, 2] | 0 | 1 |
| 10 | 052c7b1 | 0000392 | N → N | east check accepted, locked | [4, 2] | 0 | 1 |
| 11 | 05887fb | 0000392 | N → N | east check accepted, locked | [3, 2] | 0 | 1 |
| 12 | 1108eb9 | 0000392 | N → N | east check accepted, locked | [2, 2] | 0 | 2 |
| 13 | 011a6ed | 0000392 | S → S | east check accepted, locked | [3, 2] | 0 | 2 |
| 14 | 1108eb9 | 0000392 | S → S | east check accepted, locked | [4, 2] | 0 | 2 |
| 15 | 05887fb | 0000392 | S → S | east check accepted, locked | [5, 2] | 0 | 2 |
| 16 | 052c7b1 | 0000392 | W → W | east check accepted, locked | [5, 1] | 0 | 2 |
| 17 | 0b58ff5 | 0000392 | S → S | east check accepted, locked | [6, 1] | 0 | 2 |
| 18 | 035aff1 | 0000392 | S → S | east check accepted, locked | [7, 1] | 0 | 2 |
| 19 | 031aef1 | 0000392 | S → S | east check accepted, locked | [8, 1] | 0 | 2 |
| 20 | 0318ef9 | 0000392 | S → S | east check accepted, locked | [9, 1] | 0 | 2 |
| 21 | 0318ff9 | 0000392 | S → S | east check accepted, locked | [10, 1] | 0 | 2 |
| 22 | 1f18ff1 | 0000392 | E → E | east check accepted, locked | [10, 2] | 0 | 3 |
| 23 | 1f087b3 | 0000392 | N → N | east check accepted, locked | [9, 2] | 0 | 3 |
| 24 | 01087b7 | 0000392 | E → E | east check accepted, locked | [9, 3] | 0 | 4 |
| 25 | 0004190 | 0000392 | N → N | east check accepted, locked | [8, 3] | 0 | 4 |
| 26 | 00843d0 | 0000392 | N → N | east check accepted, locked | [7, 3] | 0 | 4 |
| 27 | 1080bda | 0000392 | N → N | east check accepted, locked | [6, 3] | 0 | 4 |
| 28 | 1010a92 | 0000392 | N → N | east check accepted, locked | [5, 3] | 0 | 4 |
| 29 | 0212393 | 0000392 | N → N | east check accepted, locked | [4, 3] | 0 | 4 |
| 30 | 02403b6 | 0000392 | E → E | east check accepted, locked | [4, 4] | 0 | 4 |
| 31 | 0120190 | 0000392 | N → N | east check accepted, locked | [3, 4] | 0 | 4 |
| 32 | 04043d0 | 0000392 | N → N | east check accepted, locked | [2, 4] | 0 | 4 |
| 33 | 0080bcd | 0000392 | E → E | east check accepted, locked | [2, 5] | 0 | 4 |
| 34 | 00407ad | 0000392 | E → E | east check accepted, locked | [2, 6] | 0 | 4 |
| 35 | 00a438d | 0000392 | N → N | east check accepted, locked | [1, 6] | 0 | 4 |
| 36 | 148006d | 0000392 | E → E | east check accepted, locked | [1, 7] | 0 | 4 |
| 37 | 0a4006d | 0000392 | E → E | east check accepted, locked | [1, 8] | 0 | 4 |
| 38 | 05a006d | 0000392 | E → E | east check accepted, locked | [1, 9] | 0 | 4 |
| 39 | 12d006d | 0000392 | E → E | east check accepted, locked | [1, 10] | 0 | 4 |
| 40 | 19ec06d | 0000392 | W → W | east check accepted, locked | [1, 9] | 0 | 4 |
| 41 | 12d006d | 0000392 | S → S | east check accepted, locked | [2, 9] | 0 | 4 |
| 42 | 0096b8d | 0000392 | S → S | east check accepted, locked | [3, 9] | 0 | 4 |
| 43 | 00048d2 | 0000392 | S → S | east check accepted, locked | [4, 9] | 0 | 4 |
| 44 | 01001c8 | 0000392 | S → S | east check accepted, locked | [5, 9] | 0 | 5 |

## changed_self_L

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 044402d | — | N → E | scheduled east | [6, 6] | 0 | 0 |
| 1 | 022204d | — | W → S | scheduled south | [6, 6] | 1 | 0 |
| 2 | 022204d | — | W → W | uncalibrated local | [6, 5] | 0 | 0 |
| 3 | 044402d | — | W → W | uncalibrated local | [6, 4] | 0 | 0 |
| 4 | 08884ed | — | W → W | uncalibrated local | [6, 3] | 0 | 0 |
| 5 | 101096d | — | N → N | uncalibrated local | [5, 3] | 0 | 1 |
| 6 | 021206c | 000006d | N → N | local mask identified | [4, 3] | 0 | 1 |
| 7 | 0240049 | 000006d | N → N | local mask identified | [3, 3] | 0 | 1 |
| 8 | 08004e8 | 000006d | W → W | local mask identified | [3, 2] | 0 | 1 |
| 9 | 1108d46 | 000006d | N → N | local mask identified | [2, 2] | 0 | 2 |
| 10 | 011a512 | 000006d | S → S | local mask identified | [3, 2] | 0 | 2 |
| 11 | 1108d46 | 000006d | S → S | local mask identified | [4, 2] | 0 | 2 |
| 12 | 0588404 | 000006d | S → S | local mask identified | [5, 2] | 0 | 2 |
| 13 | 052c44e | 000006d | W → W | local mask identified | [5, 1] | 0 | 2 |
| 14 | 0b58c0a | 000006d | S → S | local mask identified | [6, 1] | 0 | 2 |
| 15 | 035ac0e | 000006d | S → S | local mask identified | [7, 1] | 0 | 2 |
| 16 | 031ad0e | 000006d | S → S | local mask identified | [8, 1] | 0 | 2 |
| 17 | 0318d06 | 000006d | S → S | local mask identified | [9, 1] | 0 | 2 |
| 18 | 0318c06 | 000006d | S → S | local mask identified | [10, 1] | 0 | 2 |
| 19 | 1f18c0e | 000006d | E → E | local mask identified | [10, 2] | 0 | 3 |
| 20 | 1f0844c | 000006d | N → N | local mask identified | [9, 2] | 0 | 3 |
| 21 | 0108448 | 000006d | E → E | local mask identified | [9, 3] | 0 | 4 |
| 22 | 000426f | 000006d | N → N | local mask identified | [8, 3] | 0 | 4 |
| 23 | 008402f | 000006d | N → N | local mask identified | [7, 3] | 0 | 4 |
| 24 | 1080825 | 000006d | N → N | local mask identified | [6, 3] | 0 | 4 |
| 25 | 101096d | 000006d | N → N | local mask identified | [5, 3] | 0 | 4 |
| 26 | 021206c | 000006d | N → N | local mask identified | [4, 3] | 0 | 4 |
| 27 | 0240049 | 000006d | E → E | local mask identified | [4, 4] | 0 | 4 |
| 28 | 012026f | 000006d | N → N | local mask identified | [3, 4] | 0 | 4 |
| 29 | 040402f | 000006d | N → N | local mask identified | [2, 4] | 0 | 4 |
| 30 | 0080832 | 000006d | E → E | local mask identified | [2, 5] | 0 | 4 |
| 31 | 0040452 | 000006d | E → E | local mask identified | [2, 6] | 0 | 4 |
| 32 | 00a4072 | 000006d | N → N | local mask identified | [1, 6] | 0 | 4 |
| 33 | 1480392 | 000006d | E → E | local mask identified | [1, 7] | 0 | 4 |
| 34 | 0a40392 | 000006d | E → E | local mask identified | [1, 8] | 0 | 4 |
| 35 | 05a0392 | 000006d | E → E | local mask identified | [1, 9] | 0 | 4 |
| 36 | 12d0392 | 000006d | E → E | local mask identified | [1, 10] | 0 | 4 |
| 37 | 19ec392 | 000006d | W → W | local mask identified | [1, 9] | 0 | 4 |
| 38 | 12d0392 | 000006d | S → S | local mask identified | [2, 9] | 0 | 4 |
| 39 | 0096872 | 000006d | S → S | local mask identified | [3, 9] | 0 | 4 |
| 40 | 0004b2d | 000006d | S → S | local mask identified | [4, 9] | 0 | 4 |
| 41 | 0100237 | 000006d | S → S | local mask identified | [5, 9] | 0 | 5 |

## changed_trust

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 044402d | — | W → W | use hint, no informative translation | [6, 4] | 0 | 0 |
| 1 | 08884ed | — | N → N | use hint, translated overlap agrees | [6, 4] | 1 | 0 |
| 2 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 3 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 4 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 5 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 6 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 7 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 8 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 9 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 10 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 11 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 12 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 13 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 14 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 15 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 16 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 17 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 18 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 19 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 20 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 21 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 22 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 23 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 24 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 25 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 26 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 27 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 28 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 29 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 30 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 31 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 32 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 33 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 34 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 35 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 36 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 37 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 38 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 39 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 40 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 41 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 42 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 43 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 44 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 45 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 46 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 47 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 48 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 49 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 50 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 51 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 52 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 53 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 54 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 55 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 56 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 57 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 58 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 59 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |

## changed_revoke

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 044402d | — | W → W | use hint, no informative translation | [6, 4] | 0 | 0 |
| 1 | 08884ed | — | N → N | use hint, translated overlap agrees | [6, 4] | 1 | 0 |
| 2 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 3 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 4 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 5 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 6 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 7 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 8 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 9 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 10 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 11 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 12 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 13 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 14 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 15 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 16 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 17 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 18 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 19 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 20 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 21 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 22 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 23 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 24 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 25 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 26 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 27 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 28 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 29 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 30 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 31 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 32 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 33 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 34 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 35 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 36 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 37 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 38 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 39 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 40 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 41 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 42 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 43 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 44 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 45 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 46 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 47 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 48 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 49 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 50 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 51 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 52 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 53 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 54 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 55 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 56 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 57 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 58 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |
| 59 | 08884ed | — | N → N | use hint, no informative translation | [6, 4] | 1 | 0 |

## changed_verify

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 044402d | — | N → N | wait for translation | [5, 5] | 0 | 0 |
| 1 | 0880865 | — | S → S | reject on contradiction | [6, 5] | 0 | 0 |
| 2 | 044402d | — | W → W | uncalibrated local | [6, 4] | 0 | 0 |
| 3 | 08884ed | 000006d | W → W | local mask identified | [6, 3] | 0 | 0 |
| 4 | 101096d | 000006d | N → N | local mask identified | [5, 3] | 0 | 1 |
| 5 | 021206c | 000006d | N → N | local mask identified | [4, 3] | 0 | 1 |
| 6 | 0240049 | 000006d | N → N | local mask identified | [3, 3] | 0 | 1 |
| 7 | 08004e8 | 000006d | W → W | local mask identified | [3, 2] | 0 | 1 |
| 8 | 1108d46 | 000006d | N → N | local mask identified | [2, 2] | 0 | 2 |
| 9 | 011a512 | 000006d | S → S | local mask identified | [3, 2] | 0 | 2 |
| 10 | 1108d46 | 000006d | S → S | local mask identified | [4, 2] | 0 | 2 |
| 11 | 0588404 | 000006d | S → S | local mask identified | [5, 2] | 0 | 2 |
| 12 | 052c44e | 000006d | W → W | local mask identified | [5, 1] | 0 | 2 |
| 13 | 0b58c0a | 000006d | S → S | local mask identified | [6, 1] | 0 | 2 |
| 14 | 035ac0e | 000006d | S → S | local mask identified | [7, 1] | 0 | 2 |
| 15 | 031ad0e | 000006d | S → S | local mask identified | [8, 1] | 0 | 2 |
| 16 | 0318d06 | 000006d | S → S | local mask identified | [9, 1] | 0 | 2 |
| 17 | 0318c06 | 000006d | S → S | local mask identified | [10, 1] | 0 | 2 |
| 18 | 1f18c0e | 000006d | E → E | local mask identified | [10, 2] | 0 | 3 |
| 19 | 1f0844c | 000006d | N → N | local mask identified | [9, 2] | 0 | 3 |
| 20 | 0108448 | 000006d | E → E | local mask identified | [9, 3] | 0 | 4 |
| 21 | 000426f | 000006d | N → N | local mask identified | [8, 3] | 0 | 4 |
| 22 | 008402f | 000006d | N → N | local mask identified | [7, 3] | 0 | 4 |
| 23 | 1080825 | 000006d | N → N | local mask identified | [6, 3] | 0 | 4 |
| 24 | 101096d | 000006d | N → N | local mask identified | [5, 3] | 0 | 4 |
| 25 | 021206c | 000006d | N → N | local mask identified | [4, 3] | 0 | 4 |
| 26 | 0240049 | 000006d | E → E | local mask identified | [4, 4] | 0 | 4 |
| 27 | 012026f | 000006d | N → N | local mask identified | [3, 4] | 0 | 4 |
| 28 | 040402f | 000006d | N → N | local mask identified | [2, 4] | 0 | 4 |
| 29 | 0080832 | 000006d | E → E | local mask identified | [2, 5] | 0 | 4 |
| 30 | 0040452 | 000006d | E → E | local mask identified | [2, 6] | 0 | 4 |
| 31 | 00a4072 | 000006d | N → N | local mask identified | [1, 6] | 0 | 4 |
| 32 | 1480392 | 000006d | E → E | local mask identified | [1, 7] | 0 | 4 |
| 33 | 0a40392 | 000006d | E → E | local mask identified | [1, 8] | 0 | 4 |
| 34 | 05a0392 | 000006d | E → E | local mask identified | [1, 9] | 0 | 4 |
| 35 | 12d0392 | 000006d | E → E | local mask identified | [1, 10] | 0 | 4 |
| 36 | 19ec392 | 000006d | W → W | local mask identified | [1, 9] | 0 | 4 |
| 37 | 12d0392 | 000006d | S → S | local mask identified | [2, 9] | 0 | 4 |
| 38 | 0096872 | 000006d | S → S | local mask identified | [3, 9] | 0 | 4 |
| 39 | 0004b2d | 000006d | S → S | local mask identified | [4, 9] | 0 | 4 |
| 40 | 0100237 | 000006d | S → S | local mask identified | [5, 9] | 0 | 5 |

## changed_bridge

| Tick | Raw wall mask | Local estimate | GRU → command | Reason | Audit position after | Blocked | Pickups |
|---:|---|---|---|---|---|---|---:|
| 0 | 044402d | — | N → E | scheduled east | [6, 6] | 0 | 0 |
| 1 | 022204d | — | W → W | east check accepted, locked | [6, 5] | 0 | 0 |
| 2 | 044402d | — | W → W | east check accepted, locked | [6, 4] | 0 | 0 |
| 3 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 4 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 5 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 6 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 7 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 8 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 9 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 10 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 11 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 12 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 13 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 14 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 15 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 16 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 17 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 18 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 19 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 20 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 21 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 22 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 23 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 24 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 25 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 26 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 27 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 28 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 29 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 30 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 31 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 32 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 33 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 34 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 35 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 36 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 37 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 38 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 39 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 40 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 41 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 42 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 43 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 44 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 45 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 46 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 47 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 48 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 49 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 50 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 51 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 52 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 53 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 54 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 55 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 56 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 57 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 58 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
| 59 | 08884ed | — | N → N | east check accepted, locked | [6, 4] | 1 | 0 |
