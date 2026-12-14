# R07 — First live participant trial

Status: completed 2026-12-15. Protocol: [R07 participant](R07_PARTICIPANT.md). The trial establishes live proposal, validation, versioning and evaluation. Its result is null relative to the selective control.

## Provenance

- Executed source: `39aecef3b932a81dcb17fff22aebbc07b3a3cf75ea554f3692b6ce5e628c1a67`.
- Windows 11 build 26100, Python 3.14.6, numpy 2.3.5, scikit-learn 1.8.0.
- Operator-provided endpoint: `http://127.0.0.1:47831/v1`. Discovery succeeded without an operator-supplied API key. Model ID `unsloth-ud-iq2_xs`, reported as Qwen3.8-Flash-Next (Unsloth) UD-IQ2_XS, context 262144. No server configuration changes.
- One inference call, 2048 maximum completion tokens, 600-second HTTP socket timeout. Response finished with `stop`; 3319 prompt tokens, 1792 completion tokens (1553 reasoning tokens), 5111 total. Response ID `chatcmpl-961754573b3f44ebb9cf1afc`.
- Calibration: 12 scenarios, seeds 0–11. Fresh evaluation: 48 scenarios, seeds 2000–2047. All policies share the same candidate measurements and candidate budget. Only the participant incurs inference cost.

## Proposal and result

The participant asked whether routing could improve target acquisition while preserving recall and retained capabilities at the keep-current baseline. Its criterion was maximum mean target accuracy subject to recall and retained accuracy of 1.0 in calibration. It kept the selective rule's zero floors for target, retained and recall development deltas, and changed their weights from (1, 1, 1) to (4, 0.1, 0.1). Its rationale was to favor target gain among options with no observed development regression.

Request revision: `82d94286ead2ac9a3194dc1608713cca8fb99cae7d54ce9e0847155a8d75162a`. Response revision: `1b3ae6adf570af33a38439484fedf9eeac0b82f2155656560c0eabea3636ea87`. Candidate rule revision: `002c5680c5fcff7d6faabc38c30ebf7ea225a23146be12f8c36066599281a269`.

Calibration: candidate and selective each achieved 58.33% target accuracy, 100% retained accuracy, 100% recall, 86.11% macro accuracy and 10 adoptions. The candidate satisfied its calibration constraints without improving on selective.

### Held-out results

| Policy | Target | Retained | Recall | Macro | Adoptions |
|---|---:|---:|---:|---:|---:|
| Participant | 45.83% | 99.31% | 96.18% | 80.44% | 46 |
| Selective | 45.83% | 99.31% | 96.18% | 80.44% | 46 |
| Target-only | 61.81% | 88.19% | 80.90% | 76.97% | 48 |
| Keep | 0.00% | 100.00% | 100.00% | 66.67% | 0 |
| Random | 40.97% | 86.11% | 79.86% | 68.98% | 39 |

The candidate and selective made identical choices in all 60 scenarios. Distinct rule parameters therefore produced no observed behavioral difference. The perfect retention and recall seen during calibration did not generalize to held-out phrases. Zero development-delta floors cannot guarantee zero evaluation regression.

## Evidence

- [Raw JSON](r07_live_2026-12-15.json), SHA-256 `f7454af91ed2613b36e5a0c579c902629c47c9c71ae09bb248a42edc5c516cc1`.
- [SQLite archive](r07_live_2026-12-15.sqlite), SHA-256 `513d46da9a8a9f523a147f06674b829a1d28793b07e0890d8e14b3c6a23e17fe`.

JSON parsed successfully; 12 calibration and 48 evaluation records verified. Exact choice agreement verified independently. SQLite read-only integrity check returned `ok`; foreign-key check returned no violations. The executed code was unchanged; no additional unit-test run is claimed for this documentation iteration.

## Interpretation and next question

The participant formulated a criterion and proposed a valid, executable variant. The trial does not demonstrate autonomous improvement, new cognitive structures, or modification of model weights. A plausible limitation is that the coarse development features and common floors leave little room for different rankings among eligible options. Before another inference call, examine the candidate decision space to establish whether alternative admissible rules can produce meaningfully different behavior. The next research question is whether a participant can interpret feedback, revise or abandon a mechanism, and evaluate its revision on new held-out evidence. The present trial does not resolve that question.
