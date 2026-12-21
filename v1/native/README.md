# Embedding the PARALLAX receiver

[Header](parallax.h) · [implementation](parallax.c) · [fixed deployment inputs](../export/c99/manifest.json) · [numerical contract](tolerances.json)

The two deployed choices are the local mapper and the deterministic two-memory candidate. A third mode runs bare Core28 for timing. C includes the donor's calibration and packet formation. W4 navigation, visit history, map generation, evaluation, and research-only alternatives run in Python. Use separate state per agent. The static model may be shared after loading. Scratch space may be reused between calls that do not overlap.

## First call

The application verifies the exact 4,888-byte `core28_v1.pico` against SHA-256 `89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453`. The loader checks length and format and expands the expected finite, fixed-layout model. It is specialized for this checkpoint. It is not a general parser for other PICO files.

```c
#include "parallax.h"

/* One shared loaded model. Keep all these buffers outside the step stack. */
static px_model model;
static px_state agent, saved;
static px_work work;
static px_output output;

int prepare(const uint8_t *verified, size_t n) {
    if (px_unpack(&model, verified, n) != 0) return -1;
    px_init(&agent, PX_BENEFIT);
    return 0;
}

int begin_mission(const uint8_t *packet, size_t bytes) {
    return px_reset(&agent, packet, bytes);
}

int command(const float observation[55]) {
    return px_step(&agent, &model, observation, &work, &output);
}

void snapshot(void) { px_copy(&saved, &agent); }
void restore_for_replay(void) { px_copy(&agent, &saved); }
```

`px_init` sets a mode once. `px_reset` clears state on every mission and returns `PX_VALID` (1), `PX_EMPTY` (0), or `PX_INVALID` (−1). The latter two run the same mapper. Log malformed input separately. The absent word is four zero bytes. An all-clear estimate is `00 00 00 02`. The 25-bit estimate follows bit order north-west through south-east. The complete flag is bit 25, with higher bits zero.

Supply an aligned 55-element IEEE binary32 input. Its values are 25 walls (0 or 1, −1 for erasure), 25 resources, four previous-command bits, and the last pickup. First command bits are all zero. The one-hot thereafter records the prior returned command even on collision. Actions 0–3 mean north, south, west, east. A positive result and zero are both valid actions. Check for a negative value before moving. Values −1, −2, −3 and −4 mean respectively invalid state or limit, invalid element, multiple prior commands, and inconsistent prior command. At 60 attempts, or when five items have been collected, stop stepping. The caller owns the physical world and its terminal status.

An incomplete patch resets the binary calibration chain. Core28 receives neutral 0.5 at unobserved locations apart from known free positions. In this frozen implementation, the mapper's optimistic search can traverse 0.5. The [separate uncertainty experiment](../supplement/erasure-plan.json) quantifies keeping those locations out of the search queue.

A snapshot copies the full factual state. Restoring a branch does not restore or undo any action in a live deployment. The benchmark-only `px_replay` and `px_bench` can impose a pre-recorded previous command for paired timing. Do not pass them off as online controllers.

## Sending

Call `px_sender_init` once, then `px_observe` for each normal observation. Supply the noisy unsigned 25-bit walls and **executed** APEX movement from the preceding transition. Use −1 for a blocked or initial frame, and 0–3 for north, east, south, west. This ordering differs from PICO. Call `px_finish` once at termination. Its return value is 0 for successful formation of either an estimate or an abstention. Subsequent observations and second sends are rejected. No terminal lookahead is needed. The per-sender state is 44 bytes. The caller is responsible for the rest of the donor controller.

## Build and check

For a quick integration test with the shipped model, use the [standalone C99 replay](../export/c99/verify/README.md). It reconstructs 32 packets and checks all 3,240 decisions and state copies in the 64 recorded viewer trajectories. The [Windows test](../reports/portable.json) also verifies that each build rejects four deliberate alterations. These fixed inputs are a subset of the episode checks.

Run from `v1` in a separate extraction to keep original timing records. The compiler-free evidence check only needs NumPy. On the measured Windows host, use 64-bit x86 Python, LLVM 23.1.6 with Clang, lld-link, llvm-dlltool and llvm-size. The default path is `C:\Program Files\LLVM\bin`. Set `LLVM_BIN` for another x64 toolchain location. The optional Windows ARM64 transport also looks for Clang on PATH.

```powershell
python -B tools/test_native.py
python -B -m parallax export --format c99
```

On Unix with a compatible C99 compiler, the following is the corresponding build path. The standalone translation unit can be linked with libm. Unix hosts were not tested in this campaign.

```sh
cc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -ffp-contract=off -c native/parallax.c -o parallax.o
CC=clang python -B tools/test_native.py
CC=clang python -B -m parallax export --format c99
```

The [host contract check](../reports/native-contract.json) tests all 53,130 five-cell masks, prefix combinations, bad inputs, the one-shot sender, repeated resets, per-tick state copy, isolation and overrun. Both normal and undefined-behavior / bounds trap builds were run under x64. This does not certify every possible C implementation, compiler or input. The [independent ARM64 executable](windows_probe.c) uses a binary pipe to avoid mixing processor ABIs. The bridge verifies the binary machine type, ABI sizes, copied state, commands and outputs. The build receipts contain exact flags, SHA-256s and compiler frames.

## Measured size

| Item | Windows x64 | Windows ARM64 |
|---|---:|---:|
| Mutable receiver, includes two 112-byte states, packed map and evidence | 388 B | 388 B |
| Reusable queue or GRU workspace | 228 B | 228 B |
| Output diagnostics | 52 B | 52 B |
| Four-byte packet | 4 B | 4 B |
| Shared reference deduction for one hidden state, next state and logits | −240 B | −240 B |
| Additional non-stack bytes | 432 B | 432 B |
| Entire deepest application call stack charged | 480 B | 256 B |
| **Additional mutable estimate** | **912 B** | **688 B** |
| Additional learned weights / explicit tables | 0 / 12 B | 0 / 12 B |
| Application heap / mutable static section | 0 / 0 B | 0 / 0 B |
| Read-only section including constants and import data | 689 B | 705 B |
| Code section | 9,414 B | 8,356 B |
| Float32 input, shared | 220 B | 220 B |
| One expanded Core28, 7,256 float32s | 29,024 B | 29,024 B |
| **Working RAM with expanded weights, input and packet** | **30,396 B** | **30,172 B** |

The table counts one live receiver. Add 388 B per retained snapshot, one 4,888-byte packed image if simultaneously resident, and separate workspace for concurrent calls. The separately disconnected W4 has 5,008 packed bytes and 27,792 expanded weight bytes. Its complete Python simulator and memory wrapper are outside this receiver accounting. The C code has no per-tick allocation.

The static-frame estimate counts the maximum live chain including the common GRU work and return addresses where applicable. The calls are serial. Frames internal to the imported C runtime and math library, emulation overhead, OS, transport, setup, timers and application callers are outside this estimate. The result is a tested-build estimate, not an embedded high-water certification. Recheck compiler output on the actual target.

## Latency and parity

The same first 128 development groups supply the observation prefixes of the candidate's first condition. Rotate the order of bare Core28, mapper and candidate at each tick. Warm up on 12 episodes, then measure each of 5,094 decisions five times using QueryPerformanceCounter. Each sample times one `px_step` with a preloaded model and preallocated buffers. Timing includes neither input synthesis nor logging. The [episode benchmark](../reports/latency-replay.json) is a separate reset-inclusive statistic.

To verify the measurements on another computer, run `python -B tools/verify_timing.py` from `v1`. It reads the raw tick arrays, computes paired differences in signed integers, interpolates quantiles, checks the charged forward counts against the 128 development prefixes, and recomputes bytes from the size and stack reports. It does not require a compiler.

| Microseconds per decision, median / 95th percentile | Bare Core28 | Mapper | Two memories |
|---|---:|---:|---:|
| [ARM64](../reports/native-arm64.json) | 5.3 / 6.8 | 1.7 / 2.6 | 6.8 / 12.1 |
| [x64 on Windows on Arm](../reports/latency.json) | 6.5 / 10.2 | 2.6 / 4.5 | 8.8 / 15.2 |

These are same-host samples under concurrent research load. The 25,470 measurements per method include repeated inputs. They are not independent missions. Raw paired ticks are in [ARM64](../reports/latency-arm64-ticks.npz) and [x64](../reports/latency-ticks.npz) files. Compare columns within an architecture. The exact scope of the development parity check is recorded [here](../reports/native-paired-development.json).

### Timing after the campaigns

The [second measurement](../reports/post-timing.json) used the same binaries, sampling rule, prefixes and 12 warm-up episodes after the large replay jobs ended. Of 5,094 distinct decisions, 532 used a second forward. Each row reports median / 95th percentile in microseconds. The difference column uses signed, within-tick differences before summarizing. The candidate determines the subgroup for all three methods.

| Target and prefix | Samples per method | Bare Core28 | Mapper | Candidate | Candidate minus mapper |
|---|---:|---:|---:|---:|---:|
| ARM64, all | 25,470 | 3.2 / 8.8 | 1.1 / 3.0 | 4.1 / 11.4 | 3.2 / 9.0 |
| ARM64, one forward | 22,810 | 3.2 / 8.8 | 1.1 / 3.0 | 4.0 / 11.1 | 3.2 / 8.7 |
| ARM64, two forwards | 2,660 | 3.2 / 8.7 | 1.0 / 2.8 | 7.1 / 19.5 | 6.2 / 17.0 |
| x64, all | 25,470 | 10.4 / 11.7 | 3.6 / 6.6 | 13.8 / 23.9 | 9.4 / 20.2 |
| x64, one forward | 22,810 | 10.4 / 11.7 | 3.7 / 6.7 | 13.7 / 16.8 | 9.1 / 12.2 |
| x64, two forwards | 2,660 | 10.4 / 11.6 | 3.5 / 4.9 | 23.6 / 26.1 | 19.9 / 22.3 |

The ARM64 median decreased and the x64 median increased on this repeat. Background activity, scheduler placement, clock speed and emulation overhead were uncontrolled. The mapper was faster in both runs on both targets. Use the [paired readings and active-frame flags](../reports/post-timing.npz) for a fresh calculation. Neither measurement is a hard latency guarantee.

The numerical tolerances were fixed before any build. Absolute error must be at most 0.0005 for hidden states and 0.002 for logits. Decisions, wire bytes, status, eligibility, evidence, debit and physical outcome must match exactly. The checker stops and retains a failure file on mismatch. No tolerance allows a changed action.

### Full episode comparison

Every row below was exercised on both Windows targets. The x64 library advanced together with the simulator. The separate ARM64 process took the corresponding observation sequence. Every returned command was checked against the factual trajectory before accepting the outcome. The donor replay includes calibration and packet formation. Each sample adds nine malformed-word tests to the ordinary paired missions. The last column includes the extra tests. All three comparisons passed.

| Sample | Donor packets | Candidate missions | Mapper missions | Additional malformed | Decision ticks per build |
|---|---:|---:|---:|---:|---:|
| [Development](../reports/native-paired-development.json) | 512 | 1,600 | 1,600 | 9 | 136,755 |
| [Confirmation](../reports/native-paired-confirm.json) | 14,336 | 31,744 | 31,744 | 9 | 2,759,701 |
| [Internal repetition](../reports/native-paired-replication.json) | 1,536 | 3,712 | 3,712 | 9 | 323,507 |

Across 16,384 sends and 3,219,963 receiver ticks per build, the largest x64 absolute errors were 0.000016213 for hidden states and 0.000015259 for logits. The ARM64 maxima were 0.000009925 and 0.000016213 respectively, rounded upward here. The counts include 74,139 snapshot comparisons at tick 2 per host replay set. The extra steps taken to test the copied state are verification work and never control a second physical move. The [separate recount](../tools/verify_replays.py) reconciles the C totals and the simulator replay digests against the archived records.
