# R08 - Functional capability transfer and composition

Status: bounded functional-capability pilot completed and reproduced, 2026-12-17.

## Research question

Can a persistent participant retain executable capabilities derived from experience, inherit a capability from another lineage, and compose it with an existing capability to solve a task?

This experiment tests a system-level prerequisite for cumulative development. It moves the experimental object from classifier labels and developmental-rule coefficients to executable capabilities with provenance. It does not test whether an intelligent participant independently chooses what to learn or exchange.

## Protocol

The implementation reuses the existing SQLite archive and branching model. A bounded, interpreted DSL supports two operations: `filter_eq` and `group_sum`. Synthesis enumerates programs in this fixed grammar and accepts a result only when exactly one program explains all examples. No generated source code is executed.

Three specialists are prepared from three examples each:

- `filter_status` filters records by a supplied status value.
- `group_sum_region` groups records by region and sums an amount field.
- `filter_category` filters records by a supplied category value.

The status specialist is forked into three recipient conditions. The isolated recipient receives no capability from the aggregation specialist. The selective-transfer recipient inherits only `group_sum_region`. The unrestricted-exchange recipient receives the donor's complete capability set and experience records. The two transfer conditions then compose `filter_status` with `group_sum_region`.

Evaluation uses 12 deterministic held-out cases generated with seed `71017`. Values and records differ from the examples, while the task template and field vocabulary remain the same. Single-operation baselines are evaluated on the same cases. The experiment uses no live model calls.

## Provenance and reproduction

- Base Git revision: `5aec569a128750559c68510ec4b99c05f7aa109cae2eaa1c107945d943b46981`.
- Implementation commit: `65e24c4d2224acdec02ad0f82e23eff800cd943ef362577c6469faf90064083f` (`Add functional capability transfer pilot`).
- Environment: Windows 11 build `26100`, Python `3.14.6`, SQLite `3.50.4`, NumPy `2.3.5`, scikit-learn `1.8.0`.
- Source SHA-256, `continuum/capabilities.py`: `870c8dd9624a83263d6103c3f68d259380db9079347ecc356151d2613755c0ab`.
- Test SHA-256, `tests/test_capabilities.py`: `921cf072b98375b08aefca69cf633ca6373b7d1c007f73c28e8153805fd19bda`.
- Raw JSON SHA-256: `7fcc62c506e48ce37a5453cc91b4126383405bb105edb171878c61ca5693d4e4`.
- Raw SQLite SHA-256: `270723e90acc06930752d2645ad191018be106a9ae13cc6f228935c742e86672`.

Reproduce from the repository root with a new archive:

```powershell
.\.venv\Scripts\python.exe -m continuum.capabilities --db .scratch/r08-reproduction.sqlite --json-out .scratch/r08-reproduction.json
```

The fresh JSON and SQLite files were byte-identical to the committed raw artifacts. Both archives report `PRAGMA integrity_check = ok`, no foreign-key errors, 13 revisions and five capability artifacts. The full repository suite passed 23 tests, and the R01 regression suite passed five tests.

## Results

| Condition | Available capabilities after transfer | Composite exact matches |
| --- | --- | ---: |
| Isolated | `filter_status` | Not composable |
| Selective transfer | `filter_status`, `group_sum_region`, `composed` | 12/12 |
| Unrestricted exchange | `filter_status`, `group_sum_region`, `filter_category`, `composed` | 12/12 |

The filter-only and aggregation-only baselines each scored `0/12` exact composite-output matches. Both transfer conditions scored `12/12`.

The selective path serialized 430 bytes for the adopted capability. The unrestricted path serialized 6,731 bytes for the donor's capabilities and experience records, about 15.7 times as much. These payloads contain different information, so the figures describe the current serialization paths and are not a normalized communication-efficiency comparison or measured network traffic.

## Interpretation

The pilot verifies that the existing persistence and lineage substrate can store executable capability artifacts with provenance, transfer an artifact between branches, and create a composite artifact that executes on held-out inputs. The result gives Continuum a functional-capability substrate for experiments beyond classifier routing and developmental-rule selection.

Selective and unrestricted transfer reached the same accuracy. The pilot therefore shows a difference in transferred information volume, not an accuracy advantage for selective transfer. The isolated and single-operation controls show that neither existing component alone solved the composite task under this protocol.

## Limitations

- The DSL operations and grammar are fixed by the experimenter. Synthesis enumerates those predefined operations.
- Learning examples, transfer choices and composition choices are scripted. No participant chooses a goal, requests a capability or decides how to compose it.
- All branches share one SQLite archive. Adoption stores references to artifacts in that archive. This does not establish transfer between independently persisted processes or databases.
- The 12 held-out cases use one narrow task template. They do not establish broad generalization or durable learning across task families.
- Exact-output accuracy is the only task outcome measured. The experiment does not measure retention under subsequent learning, individual differentiation or collective problem solving.
- No live model was involved. No novel primitive, autonomous intelligence, neural-weight change, open-ended learning or consciousness was demonstrated.

## Next research question

Can independently persisted participants identify a capability they lack, acquire a useful capability from another participant, and compose it with their own experience while preserving distinct histories?

The next iteration should first make capability export and import work across separate archives with verifiable provenance. It should then compare participant-selected acquisition against isolation, fixed selective transfer, unrestricted exchange and random choice on fresh task families. Decisions must be frozen before held-out evaluation. Accuracy, retention, imported information volume and capability diversity should remain separate measurements. A live model call is justified only when the protocol tests this participant-level decision in the persistent system, not merely its ability to emit a DSL program.
