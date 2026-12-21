# What the experiment tests

Reviewed on 21 December 2026. This focused check follows the [pilot bibliography](../../PARALLAX/SONAPSE-SUPERMIX-PARALLAX.md). It establishes substantial prior work. Priority for the particular combination of constraints remains unresolved.

| Problem | Prior result or design | Difference evaluated here |
|---|---|---|
| Detector calibration from motion | [Hardie, Hayat, Armstrong and Yasuda, Applied Optics 2000](https://opg.optica.org/ao/abstract.cfm?uri=ao-39-8-1241) estimate detector nonuniformity from registered views. [Arendt, Fixsen and Moseley, 2000](https://arxiv.org/abs/astro-ph/0002258v1) study the dependence of calibration on dither geometry. | The signal is binary. Fixed-position inversions appear as XOR differences on translated grid edges. Only the courier has direct odometry. |
| Selecting informative motion | [Schneider et al., IEEE Sensors Journal 2019](https://doi.org/10.1109/JSEN.2019.2893809) identify informative segments of visual-inertial trajectories. [Wang et al., 2025 preprint](https://arxiv.org/abs/2506.13420v1) optimize ground-robot calibration paths with a Fisher information criterion. | Two early moves at most. The intervention spends a real move even on collision. Scoring rewards an eventual task completion. |
| Adaptation and robustness training | [Kumar et al., RSS 2021](https://roboticsproceedings.org/rss17/p011.html) train a base policy with a separate adaptation module. [Skand et al., CoRL proceedings 2025](https://proceedings.mlr.press/v270/skand25a.html) evaluate training with masked sensors. | Both controllers stay frozen, with an external correction, a factual local trajectory, and observation-only interventions. |
| Online frozen-policy repair | [Ziegler et al., October 2026 preprint](https://arxiv.org/abs/2610.36852v1) use a structured locomotion surrogate. In simulated Go2 tests they report 259/640 uncorrected, 382/640 online and 429/640 with offline diagnosis. Their other robot results use separate fits. | Here the donor solves a different mission and disconnects. The recipient receives one possibly stale word, with no sender score or change flag. Each result depends on behavior that may suppress its own future evidence. |
| Cross-task advising | [Campbell et al., CoLLAs 2023](https://proceedings.mlr.press/v232/campbell23a.html) guide exploration with a source teacher. [Guo et al., CoLLAs proceedings 2025](https://proceedings.mlr.press/v274/guo25a.html) examine advice when rewards differ. | Only the calibration is communicated. A shared action order, teacher access to recipient observations, and teacher queries during deployment are all absent. |

The closest repair study already tests an external intervention around a frozen policy and checks the task outcome. Its simulated walking rates cannot serve as a numerical baseline for courier missions. The informative comparisons here use the same layouts, sensor replacements, command accounting and donor deployments.

## Programme lineage

The [portfolio](../../PARALLAX/portfolio.csv) and [prior plan](../../PARALLAX/SONAPSE-SUPERMIX-PARALLAX.md) informed these design choices. The first three rows below describe conceptual influences, without importing their results into the experiment.

| Sources | Design decision |
|---|---|
| [COUNTERPOINT](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT) and [CROSSWIRE](https://github.com/kai9987kai/CROSSWIRE) | Keep multiple explanations of a reading. Match the evidence acquisition budget and test indistinguishable pairs. |
| [SUPERMIX-central](https://github.com/kai9987kai/SUPERMIX-central), [Tether](https://github.com/kai9987kai/Supermix-Tether), [FAULTLINE](https://github.com/kai9987kai/FAULTLINE) | Charge observations and keep correlated failures. Count simultaneous blocked agreements. |
| [GEOMETRIA](https://github.com/kai9987kai/SONAPSE-SUPERMIX-GEOMETRIA), [TRANSFER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER) and [WAYFINDER](https://github.com/kai9987kai/SONAPSE-SUPERMIX-WAYFINDER) | Allow ordinary mapping and task-oriented checks to beat the recurrent model. The untrained prior, state reset and local map each have their own arm. No claim about mean-state transfer is tested. |
| [PICO C99](https://github.com/kai9987kai/sonapse-pico-c99), [PICO Studio](https://github.com/kai9987kai/SONAPSE-PICO-STUDIO), [RELAY](https://github.com/kai9987kai/SUPERMIZ-SONAPSE-RELAY) and [Pipeline](https://github.com/kai9987kai/SONAPSE-SUPERMIX-Pipeline) | Adopt restore tests, evidence playback and separate runtime measurements. The C99 controller in this tree is a new implementation. |
| [AXIOM GATE at the local source pin](https://github.com/kai9987kai/SONAPSE-AXIOM/blob/1817dd936a937b3bb4e17b45033b10b26e7ee896/docs/GATE.md) | Reuse the existing camera exchange benchmark, released classifiers and archived schedule. Separate a free ambiguity from purchasing an additional voice observation. |

Direct source reuse, exact object identities, data transformations and licences are listed in [the notices](../UPSTREAM_NOTICES.md).
