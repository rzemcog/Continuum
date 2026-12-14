# R07 — Participant proposal protocol

Status: implemented and locally verified with scripted responses on 2026-12-15. First live trial completed on the same date; see [live result](R07_LIVE.md).

## Protocol

`continuum/mechanism_participant.py` reuses the control experiment's candidate generation, scoring, rule interpreter and persistent archive. The participant receives 12 calibration scenarios (seeds 0–11) with all alternatives' development deltas and calibration outcomes, the fixed controls, and a description of the executable rule family. The participant may formulate its own research question and criterion, and returns one JSON proposal with `question`, `criterion`, `reason`, and `rule`. The rule is a bounded set of weights and floors, as defined in the [control pilot](R07_CONTROLS.md). It cannot modify the evaluator, datasets, resource budget or external permissions. The research criterion is recorded separately from all accuracy measurements.

The archive persists the calibration observation before the model call. It stores the raw returned content, response metadata, parsed proposal or validation error and a new candidate revision linked to that record. Only after a valid candidate is committed does it generate 48 evaluation scenarios (seeds 2000–2047) and compare the candidate against the same fixed and random controls. Evaluation phrases differ from the training, development, calibration and first control pilot phrases. These phrases remain operator-authored and lexically related to the same small task domain. No evaluation outcomes are supplied to the participant before proposal. No proposal is automatically adopted into an existing lineage.

An invalid or unavailable response is archived without generating evaluation scenarios. There is one bounded inference call in the protocol, no automatic retry or repair. The response and evaluation data are also exported as JSON. The endpoint and model identifier are explicitly supplied by the operator. Live call counts, tokens, errors and model response metadata belong in the experimental record; the controlled comparison matches the candidate evidence budget, not inference cost.

## Run

Verify the served model and access at the operator-provided endpoint. If authentication is required, set `CONTINUUM_API_KEY` through the authorized environment. Do not copy the key into commands, logs or the repository. Invoke from the repository root with a new database path and verified model identifier:

```powershell
.\.venv\Scripts\python.exe -m continuum.mechanism_participant --db new-r07-participant.sqlite --endpoint http://127.0.0.1:47831/v1 --model unsloth-ud-iq2_xs --max-tokens 2048 --timeout 600
```

Save the returned JSON with the SQLite archive and record hashes, environment and source revision before interpreting the result. The earlier discovery attempt at port 18500 returned 401 (`missing or wrong API key`); the documented environment variable was absent. The operator subsequently supplied port 47831, where discovery and the first live trial succeeded without an operator-supplied key. Verify the endpoint and model again before future runs.

## Local verification and limitations

Scripted tests verify that the request is committed before the participant returns, the candidate revision is committed before evaluation scenarios are created, invalid proposals retain their raw content without evaluating the holdout, and the fresh evaluation phrases have no exact overlaps with earlier datasets. All 21 local tests passed (16 workbench/inheritance/lab/mechanism/participant tests and five R01 tests) in the approved environment. The CLI help was invoked successfully. The shared HTTP request function in `continuum/lab.py` now accepts an experiment-specific system prompt with its prior default unchanged. The live trial subsequently verified the successful response path. The prior control run's exact source is preserved in commit `c1de2ff`; subsequent validation hardening rejects oversized numeric inputs without changing valid rule semantics.

The implementation permits one participant-authored variant of a constrained developmental mechanism. It does not yet support participant-authored executable code, autonomous mechanism revision after feedback, novel cognitive structures, or modifications to the model's own parameters. A later evaluation of revised rules needs new held-out evidence. The first live trial establishes a narrow participant-proposal and evaluation lifecycle, with no improvement over the selective control.
