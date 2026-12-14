# R07 — Participant proposal protocol

Status: implemented and locally verified with scripted responses on 2026-12-15. Live trial pending authentication. This is a protocol and implementation verification, not a live participant result.

## Protocol

`continuum/mechanism_participant.py` reuses the control experiment's candidate generation, scoring, rule interpreter and persistent archive. The participant receives 12 calibration scenarios (seeds 0–11) with all alternatives' development deltas and calibration outcomes, the fixed controls, and a description of the executable rule family. The participant may formulate its own research question and criterion, and returns one JSON proposal with `question`, `criterion`, `reason`, and `rule`. The rule is a bounded set of weights and floors, as defined in the [control pilot](R07_CONTROLS.md). It cannot modify the evaluator, datasets, resource budget or external permissions. The research criterion is recorded separately from all accuracy measurements.

The archive persists the calibration observation before the model call. It stores the raw returned content, response metadata, parsed proposal or validation error and a new candidate revision linked to that record. Only after a valid candidate is committed does it generate 48 evaluation scenarios (seeds 2000–2047) and compare the candidate against the same fixed and random controls. Evaluation phrases differ from the training, development, calibration and first control pilot phrases. These phrases remain operator-authored and lexically related to the same small task domain. No evaluation outcomes are supplied to the participant before proposal. No proposal is automatically adopted into an existing lineage.

An invalid or unavailable response is archived without generating evaluation scenarios. There is one bounded inference call in the protocol, no automatic retry or repair. The response and evaluation data are also exported as JSON. The endpoint and model identifier are explicitly supplied by the operator. Live call counts, tokens, errors and model response metadata belong in the experimental record; the controlled comparison matches the candidate evidence budget, not inference cost.

## Run

Verify the served model and access with the operator's configured key. Do not copy the key into commands, logs or the repository. Set `CONTINUUM_API_KEY` through the authorized environment, then invoke from the repository root with a new database path and verified model identifier:

```powershell
.\.venv\Scripts\python.exe -m continuum.mechanism_participant --db new-r07-participant.sqlite --endpoint http://127.0.0.1:18500/v1 --model VERIFIED_MODEL_ID --max-tokens 2048 --timeout 600
```

Save the returned JSON with the SQLite archive and record hashes, environment and source revision before interpreting the result. The currently known endpoint returned 401 (`missing or wrong API key`) on discovery; the documented environment variable was absent. Its served model identifier has not been reverified. No live call was made in this iteration. The command above is a proposed invocation, not a successful execution.

## Local verification and limitations

Scripted tests verify that the request is committed before the participant returns, the candidate revision is committed before evaluation scenarios are created, invalid proposals retain their raw content without evaluating the holdout, and the fresh evaluation phrases have no exact overlaps with earlier datasets. All 21 local tests passed (16 workbench/inheritance/lab/mechanism/participant tests and five R01 tests) in the approved environment. The CLI help was invoked successfully. The shared HTTP request function in `continuum/lab.py` now accepts an experiment-specific system prompt with its prior default unchanged. Actual remote response behavior remains untested for this new protocol. The prior control run's exact source is preserved in commit `c1de2ff`; subsequent validation hardening rejects oversized numeric inputs without changing valid rule semantics.

The implementation permits one participant-authored variant of a constrained developmental mechanism. It does not yet support participant-authored executable code, autonomous mechanism revision after feedback, novel cognitive structures, or modifications to the model's own parameters. A later evaluation of revised rules needs new held-out evidence. A successful first trial would establish only a narrow participant-proposal and evaluation lifecycle.
