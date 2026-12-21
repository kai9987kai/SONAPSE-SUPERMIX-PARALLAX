# Reading the PARALLAX records

The primary data are in [confirm](../runs/confirm/) and [replication](../runs/replication/). The [scorer](../tools/independent_score.py) consumes these directly. Numerical inputs and checkpoint names come from the [freeze](../runs/freeze/protocol.json). Decimal rates in CSV and JSON are unrounded computations. Reported percentage-point differences use paired binary outcomes before rounding.

## A minimal read-only check

Run in `v1` with the pinned environment. The import below loads no project code. The call verifies both seals, donor links, method coverage and outcomes.

```python
from tools.independent_score import load_panel, outcome_table

groups, donors, cells, design, run, fingerprint = load_panel("confirm")
rows = outcome_table(cells, donors, design, run["methods"])
for row in rows:
    if row["method"] == design["C"]:
        print(row["regime"], row["wins"], row["n"],
              row["vs_L_wins"], row["vs_L_ties"], row["vs_L_losses"])
```

`python -B tools/independent_score.py --profile confirm` goes further, recalculating all six decisions and checking every outcome-table row. It takes the observed data as input, with the audit used for coverage. The numerical answers in the primary report are read only after the independent estimates have been computed.

## Keys and physical units

- `groups.json` stores one source and target pair per `id`. Members of `groups` include `family`, `cluster`, `repeat`, `split`, `topology`, original layout generator seeds `source` and `target`, both canonical layout hashes, the original project fingerprints, `mask`, `other`, event seed `event`, scheduled wall opening `door` and additional diagnostic inclusion `stress`. These fields never enter a deployed policy.
- `donors.json` contains the physical sender result plus assigned diagnostic controls. The original sender-only records live in `sender/*.jsonl.gz`. The sole live message is `packet`. `bars` is a separate 11-byte transcript and `short` its decoded four-byte estimate at that same horizon. `shuffled_id`, `shuffled_packet` and `unrelated` are evaluator-side assignments. A four-byte value is shown in transmitted byte order. Decode with `int.from_bytes(bytes.fromhex(value), "little")`.
- For a given profile, the recipient key is `(g, r, m, checkpoint)` in `locked/*.jsonl.gz`. The group key `g` joins on source and target ID. The `r` field names the regime, `m` the method and `checkpoint` the first 16 characters of the Core28 digest. The stage manifest holds the complete digest and model identities. The same source can appear in several conditions and in many method rows.
- A `cluster` is the sensor-pair resampling unit. Healthy cases instead condition on a fixed all-clear sensor and use independent layouts. The allocated row and column pairs have disjoint masks and exclude all retired devices. Repeats within a device are correlated. Do not divide by the raw episode count for inference.
- Each `config.json` pins the experiment and execution code. Each five-digit `.ok` is the per-shard record containing timing, count, SHA-256 and the digest of the canonical configuration. `complete.json` lists the independent marker hashes. Native and alternate-simulator replay have separate verification segments. A zero count of execution exceptions says nothing about ordinary mission failures.

## Recipient fields

| Fields | Interpretation |
|---|---|
| `D`, `win`, `pickups` | Source win, receiver win and receiver resources collected. Never count the same source more than once per deployment when reporting sender performance. |
| `steps`, `path`, `hits` | Physical command count, command string and blocked attempts. A collision uses a step. North, south, west and east are `N S W E` in PICO index order. APEX uses `N E S W`. |
| `packet`, `bytes`, `parse` | Delivered estimate in wire order, charged transmission length and parsing status. A no-channel arm records four placeholder zero bytes and charges 0 B. A transmitted abstention charges 4 B. The transcript charges 11 B. Oracle mid-swap can charge 8 B. |
| `probes`, `probe_ticks`, `blocked_probes`, `passive` | Explicit diagnostic debits, an eight-bit mask of their times, failed attempts and all other decisions. Bit t indicates a charged probe at tick t. |
| `overrides`, `checks` | Commands differing from the logged task base and active rule evaluations. The latter also include agreement ticks. Neither count is a synonym for `probes`. |
| `calls`, `peak_calls`, `first_calls`, `second_calls`, `recomputed` | Total Core28 forwards, maximum on one tick, ticks with at least one forward, ticks with at least two, and all calls beyond those. For the development-only one-state replay arm, total replays equal calls minus steps. |
| `local_forwards`, `advice_forwards` | Branch forwards in the later matched study. The selected benefit policy uses one local call per step and one additional call per active packet frame. Mapper uses no Core28 calls. |
| `first`, `used`, `reject` | First advice use, count of active frames and first rejection. Use means the corrected branch can propose a move. It does not imply it changed the command. |
| `found`, `disagrees`, `conflicts` | First complete local estimate, first recognized disagreement with a complete estimate, and cumulative evidence contradictions. A first solution can later expire. |
| `branch_diff`, `agree`, `agree_blocked` | First different simultaneous proposals, count of simultaneous agreements and how many of those moves hit a wall. Agreement need not imply correctness. |
| `first_L`, `before_id` | First actual command diverging from the selected local path. The latter is populated only if that divergence precedes full identification or identification never occurs. |
| `post_reject` | In the dual factorial arms, first difference from the matched single-state command at or after the rejection tick. |
| `door_visible` | Whether the scheduled opening was inside this agent's 5×5 patch on the event tick. A path-dependent diagnostic. |

Event indices are zero-based, with −1 for no event. Use full command strings to distinguish two wins with different paths from complete identity. The discordance CSV covers every candidate rescue and prior win lost. Its field `local_mask` denotes the **tick of first local identification**, not the integer mask. Truth comes from the group and fault schedule.

## The other records

- `runs/development/local` initially measures local policies against the fixed east–south control. `factorial` and `rules` retain the original direct return to the mapper. Their reporting names have the `mapped_` prefix. The later `history` and `choices` stages implement the recurrent-state isolation. `external` contains the compatible validation references. `learned` contains closed-loop evaluations of all integer artifacts. The verified full development screen contains 111,360 receiver records. Validation-only percentages are distinct from training and all-development figures.
- `runs/development/forks` contains a record for every eligible training group and primary condition, including `sample: null` when no decision occurred. Each non-null decision contains four feature rows and four signed targets. A fifth continuation, when needed, reproduces the rule's exact diagnostic debit on a command also offered by a task branch. It is excluded from fitting. `rule_i` identifies the actual path. [Training evidence tests](../tests/test_counterfactual.py) check every input prefix, signed outcome and exported artifact.
- `runs/traces/PROFILE/index.json` lists every archived case by role and hash. Paired `.agent.json.gz` and `.audit.json.gz` files separate legal observations and policy internals from truth. Sensor inputs are 220 bytes of hexadecimal little-endian float32. Read with `struct.unpack("<55f", bytes.fromhex(tick["obs"]))`. The `courier` subdirectory includes the first donor failures in each regime. A source trace is replay evidence for a single recorded mission.
- [Diagnostics](diagnostics-confirm.json) contain sender counts, rescues and losses by evidence status and the number of structured clusters with any loss or both signs. Rejection, event visibility and the number of attempts can depend on the path. Their strata cannot identify the causal value of a move.
- The [independent simulator](../tools/recheck.py) calculates its own sensor patch, resource display, command one-hot, noise schedule, action physics, beacon and counters. It shares frozen controllers and layout generators. Its input checks are complementary to native parity and the scorer.
- [Replay verification](../tools/verify_replays.py) joins the original compressed sender and recipient records to the alternate simulator's SHA-256 digests. Each digest commits to the donor row followed by one method dictionary per condition in order. The same tool derives expected counts for each C replay segment from the raw rows, including the nine separate malformed checks per profile, then checks the maximum state and logit errors. It uses only the standard library.
- Every line in [the ledger](../runs/ledger.jsonl) records one completed operation. [Run costs](runtime-cost.json) list superseded output hashes and associated copies where available. The earlier development tables and original export manifest were reconstructed only when their exact historical hashes matched. Two older timing-bearing reports have superseded digests. Their current versions, the original stages and training targets are separately checked.

The [pilot](../../PARALLAX/) has its own field conventions and fallback rules. All four panels are fixtures. None contributes a new observation to the frozen score.
