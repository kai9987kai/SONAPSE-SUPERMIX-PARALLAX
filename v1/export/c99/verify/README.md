# Run the decision replay without Python

Keep this folder beside the exported controller files. Start inside `export/c99/verify`. Check [the deployment manifest](../manifest.json) first, especially the model SHA-256 `89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453`. The test uses the fixed Core28 artifact and expects IEEE binary32. [Vector provenance](vectors.json) lists the exact observation files.

```sh
cc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -ffp-contract=off ../parallax.c replay.c -lm -o replay
./replay
```

On Windows with a configured Clang and Windows SDK command prompt, use the same source files and omit `-lm`. Run `.\replay.exe`. On the original Windows on Arm host, the tested SDK-free command from `v1` is `python -B tools/portable.py`. Python orchestrates the builds and compares the vector bytes. Each resulting program uses C alone. The [build and exit codes](../../../reports/portable.json) cover x64 and ARM64 with Clang bounds and undefined-behavior traps. Unix execution remains untested.

## What it checks

This is a deterministic fixed-input test. It uses 32 viewer examples from 25 donor groups and 11 conditions. Each example repeats packet formation from recorded public readings, then checks candidate and mapper on **their own** recorded observations. The test feeds back each returned command. It compares the selected actions, both GRU proposals where applicable, mapper fallback, activation, probe, rejection, axis coverage, selector reason, forward count and known bits. A second run of each step from a copied state must produce the same state and outputs. The test performs 715 donor updates, 3,240 recipient steps and 3,240 extra snapshot steps. The host simulator checks the full physical trajectories separately.

`replay.pxv` is 91,285 bytes. Its SHA-256 is `d7ce72dccde5547394c545f0fb8ea2bb4dc7e1118d1fbde6720fb1ea692d1d08`. Integers are little-endian. The header is `PXV1` and a 16-bit example count. Records are in the viewer's example order.

- Each sender record starts with four expected packet bytes and an 8-bit length. Each observation is one 32-bit wall word and one motion byte in APEX order. Four denotes no movement.
- Candidate then mapper records each start with an 8-bit length. Each frame contains three 32-bit words for wall ones, erased cells and resources, then pickup, expected action, active, probe, reject, axes, reason, calls, local proposal, corrected proposal and fallback as individual bytes. An unavailable proposal is 255. The last 32-bit word encodes known mask positions.
- The earlier return value supplies the four command-history bits. Expected fields only check the result. The file contains no masks from the evaluator, maps, physical positions, case identifiers or future outcomes as decision inputs.

Zero means success. Exit 20 indicates file access, 21 format or length, 22 model, 23 sender, 24 reset, 25 step, 26 snapshot, 27 action and 28 diagnostics. The test driver also checks altered action, truncation, trailing data and a changed expected packet on temporary copies. Keep the binary and file I/O outside inference memory accounting.
