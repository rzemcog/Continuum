# R07 — Developmental rule controls

Status: bounded executable mechanism and fixed-policy controls completed, 2026-12-15. Participant-generated mechanism testing is pending.

## Question and protocol

Can a recipient modify its rule for selecting inherited capabilities and investigate the resulting trade-offs? The existing laboratory records free-text mechanism proposals without executing them. This pilot makes one specific mechanism executable: a versioned donor-selection rule. It reuses the persistent inheritance substrate and its trained classifiers.

In each scenario, a recipient initially has one specialist (calculate or search). Three donors offer the other specialist. Donor training uses the existing positive and recall-negative examples, with a seeded number of additional other-role negatives and flipped labels. Profiles and donor order vary deterministically. Each donor is adopted on a separate fork; the recipient and donor lineages remain unchanged.

Each alternative is represented by its change in target, retained and recall development accuracy relative to the recipient. A rule contains three weights in [0, 4], at least one nonzero, and three minimum acceptable changes in [-1, 0]. Among eligible alternatives it selects the largest positive weighted sum; ties favor keeping the original or the first best donor. The rule is declarative data, not executable source code. It cannot change labels, training, resource limits or external permissions. All four policies have the same three candidate measurements available. This controls the information and candidate-generation budget, not the cost of obtaining a rule from a model.

- Selective: weights 1, all floors 0. This is a batch selection analogue of the earlier R03 selective adoption rule; it does not reproduce the sequential adoption protocol.
- Target-only: target weight 1, other weights 0, floors -1.
- Keep: retain the original branch.
- Random: one seeded uniform choice among the three donors and keeping the original. The exact uniform expectation is also reported below.

Calibration uses seeds 0–11 and the existing nine TEST phrases. Held-out evaluation uses seeds 1000–1047 and a separate, fixed 18-phrase set. Neither set is used to calculate the decision features (the six DEV phrases). The evaluation sets are operator-authored and the held-out results are now public within the project; a later confirmation of a researcher-informed rule requires a fresh holdout. The CLI accepts an optional JSON candidate rule, validates it and stores its immutable revision before running scenarios. In this execution no candidate rule was provided. The two fixed executable rules are themselves different mechanisms; the experiment does not establish that a participant designed either.

## Execution and provenance

Base revision `c0f060ed0d3abe8121f5ba664db32c23a90a411dc6a08bb0ea03cdfbcef81c4a`. Executed Windows 11 build 26100, Python 3.14.6, NumPy 2.3.5, scikit-learn 1.8.0. No inference backend used. Exact executed source SHA-256:

- `continuum/mechanisms.py`: `2abd87ef7dfb5852f252dc1e8f1a8a184e4a9046078ac77adaa6280e1c4390b8`
- `continuum/inheritance.py`: `6a74fd531bd3e3569ea5ede88d9b39ea7379ac0f1630ae5c10ecce4dfc9fb922`
- `continuum/workbench.py`: `ce998f0a79e56e1f9b9df830bdfc919983911a39583bfab96bd789d60ed77a1b`

Reproduce with a new database from the repository root:

```powershell
.\.venv\Scripts\python.exe -m continuum.mechanisms --db new-r07.sqlite
```

Raw [JSON](r07_controls_2026-12-15.json) SHA-256 `4b39b0a3c03e81651bc72b2ecdbf298a13378e07b4985f66428d076e5c270fa7`; [SQLite](r07_controls_2026-12-15.sqlite) SHA-256 `5eeb94c0e0343ff03c53a6ef3f4530e6ae47feffad71b8e6eea05a5873fe5f46`. JSON retains the seed, revision references, development deltas, policy choices, held-out class scores for all options and dataset digests. SQLite preserves classifier artifacts, donor training labels and candidate/recipient histories.

## Observations

Mean accuracies (%) over 48 held-out scenarios:

| Policy | Target | Retained | Recall | Macro | Donors selected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selective | 39.24 | 97.57 | 96.88 | 77.89 | 46/48 |
| Target-only | 57.64 | 85.42 | 80.56 | 74.54 | 48/48 |
| Keep | 0.00 | 100.00 | 100.00 | 66.67 | 0/48 |
| Random | 22.22 | 98.96 | 95.49 | 72.22 | 34/48 |

The exact uniform random expectation for macro accuracy over these same alternatives is 71.59%. Selective and target-only differ on 15 of 48 choices. Calibration macro means are 86.11%, 72.22%, 66.67% and 73.15% respectively. The selective rule's calibration macro score exceeds its held-out score by 8.22 percentage points, with both scenario seeds and evaluation phrases changing. This difference cannot isolate which change accounts for the gap.

The 13 workbench/inheritance/lab/mechanism tests and five R01 tests passed in the approved execution environment. Initial sandbox execution failed on temporary directory access and SQLite opening (`WinError 5` and `sqlite3.OperationalError`); no code-test failures are inferred from that attempt. The verification script recomputed all 240 option measurements and both deterministic rule choices, checked all 60 original recipient heads, versioned rules, summaries, SQLite integrity and foreign keys. All checks passed.

Live endpoint discovery at the previously used Strata address returned `401 authentication_error: missing or wrong API key`, both without a key and with the existing default `local`. `CONTINUUM_API_KEY` was absent. No live model call was made and the served model ID was not reverified.

## Interpretation and limitations

The control environment now demonstrates a real, reproducible effect of changing one developmental rule, and a trade-off between target acquisition and retention. A strong fixed baseline is necessary: the simpler R03/LAB result was already matched by fixed selection. A participant must be allowed to define which trade-offs matter before seeing confirmation outcomes; macro accuracy is an experimenter's descriptive statistic, not a universal fitness function.

The scenario count is not a count of independent tasks: the same underlying training phrases, two specialist types, six development phrases and fixed evaluation phrases recur. Donor variation is artificial. No inference overhead is included. This is an experiment with a constrained policy family, not arbitrary mechanism synthesis, recursive self-improvement, neural plasticity or evidence of open-ended intelligence. It evaluates a single adoption decision, not a long developmental trajectory. The stronger target-only acquisition comes with lower retention and recall. Neither policy dominates across all outcomes.

Next: expose calibration evidence and the rule schema to a live participant, freeze its explicit hypothesis, criterion and proposed rule before evaluation, and evaluate against these controls on new scenario seeds and a fresh evaluation set. Record any invalid proposal and raw responses. Investigate revision or rejection after observations using a separate evaluation set for any further confirmation. Keep candidate and original lineages recoverable.
