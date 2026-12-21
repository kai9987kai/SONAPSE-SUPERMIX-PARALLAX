# PARALLAX pilot kit

**Start with `explore.html`.** Open it from the extracted folder in a browser. Switch from random faults to two-row replacements. The slider reweights observed success rates. It does not run new episodes. Case 26 on the random panel illustrates a correct and a harmful handoff on the same map.

Read `SONAPSE-SUPERMIX-PARALLAX.md` for the proposed project, reference studies, limitations and a Codex implementation brief. Only the exploratory comparisons described in sections 1 and 2 are implemented here. The proposed dual-history controller and its confirmatory tests remain future work.

## Reproduce on a laptop

Tested with CPython 3.12.16 and NumPy 2.3.5 on Linux CPU. The vendor code and both model files are included. No network is needed after installing NumPy. From this directory on Windows, run the following in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py
```

On macOS or Linux use the corresponding commands.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduce.py
```

The reproduction script runs nine tests and regenerates every study in temporary directories. It checks the four CSV digests against the archived data. The included `reproduction.log` is the second execution from this workspace. Differences between numerical libraries or platforms may change predictions. Investigate the first changed row before pooling any results.

For a shorter check or to retain results, use the following with the environment active. Output folders must be new. The final two full reruns draw on the packaged development ledgers by design.

```sh
python -m unittest -v test_research
python pilot.py --n 8 --out small-check
python pilot.py --out new-pilot
python challenge.py --out new-stress
python bridge.py --source new-stress/episodes.csv --out new-bridge
python twins.py --out new-twins
```

## Evidence guide

| Directory | Data and interpretation |
|---|---|
| `evidence/` | First 256 random masks. One row per donor and recipient map pair. Passive, fixed and seek refer to donor policies. The wrong-message diagnostic shifts the passive packets by one row. |
| `stress/` | Second 256 map pairs with a retained and a changed sensor. Fault positions are resampled while preserving the centre bit. |
| `bridge/` | Additional rule on the stress maps. One early check. The extra row fault here changes fault count. |
| `twins/` | 256 new pairs. Faults are complements within two noncentral rows. Both have the same five inverted bits by count. A horizontal comparison cannot expose the change. |
| `apex/` and `ascent/` | Pinned upstream source subsets and released models under their included MIT notices. Files renamed or relocated by path are listed in `SOURCES.json`. Empty package initialisers were added. |

Each study includes `episodes.csv` and `summary.json`. A win is one completed mission. In the main screen `d_` and `r_` denote source and recipient. Elsewhere `same_` and `changed_` indicate the recipient sensor condition. `self_L` is the fixed local east–south control. `found_at` and `rejected_at` are zero-based observation indices. A value of −1 means the event never happened. `used` records whether a hint was ever applied. The four-byte packet is displayed in transmission order as eight hexadecimal characters. A valid complete mask can be all clear, which is different from the zero abstention word.

The repository inventory includes 299 public entries. The review level specifies whether a README was retrieved or only the repository name was screened. A README blob ID identifies that file, not an entire commit. The source manifest pins the exact commits of the two executed policies. No upstream repository has been modified.

## Check the package

`SHA256SUMS` lists the archived files apart from itself. Run `sha256sum -c SHA256SUMS` from this directory where available. These checks establish integrity relative to the supplied manifest. They do not establish independent replication.

