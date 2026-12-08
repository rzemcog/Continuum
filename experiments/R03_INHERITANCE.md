# R03 — Persistent capability inheritance pilot

Status: executed local integration experiment, 2026-12-08. R03 remains open.

## Question and protocol

Can a persistent recipient adopt an independently trained capability from another lineage, preserve its own capability, and reject a harmful replacement? Reuse the workbench archive, features, dataset and scikit-learn training implementation. Independently content-addressed modules and persisted branch heads extend the earlier persistence and workbench prototypes.

Each specialist is a binary logistic classifier trained on eight positive route examples and eight negative recall examples. A recipient learns calculate; a donor learns search; a stress-test donor learns search with reversed labels. Composition chooses the largest positive specialist logit, falling back to recall. The recipient adopts artifact references without retraining. The recall examples are shared, so the experience streams are only partially independent.

Close and reopen the database before adoption. Compare three fixed policies in both donor orders: always adopt, never adopt, or accept only when development accuracy improves without any class regression. All policies evaluate both candidates. Preserve rejected revisions. The centralized multiclass router trained on all 24 unique training phrases is a reference, not a compute-matched baseline. Evaluate using nine separate test phrases, three per class.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest -v experiments.test_r01
.\.venv\Scripts\python.exe -m continuum.inheritance --db r03-new.sqlite
```

Base revision: `c87df82ceabed82bbf1ec9ed6ce4f6ed4e531e919a7ad877669e41cd5627327f`. Executed working-tree SHA-256 (Windows checkout): `continuum/inheritance.py` `0671dd831441e362db6063ed1d451f040b59e1b7e87b8231fd87f3e79f76de3e`; `continuum/workbench.py` `ce998f0a79e56e1f9b9df830bdfc919983911a39583bfab96bd789d60ed77a1b`; `tests/test_inheritance.py` `999bad6143afa9391371018db9a196e97ead620ed22b0ac314245591807d9c59`.

Environment: Windows 11 build 26100 x64; Python 3.14.6; SQLite 3.50.4; NumPy 2.3.5; scikit-learn 1.8.0; SciPy 1.18.1; CPU; logistic regression `random_state=0`. No stochastic population repetitions.

Initial sandbox test attempts failed with `sqlite3.OperationalError: unable to open database file` and cleanup `WinError 5` in Python-created temporary directories, including under the repository. Approved execution outside that sandbox passed five R01 tests (0.449 s) and seven workbench/inheritance tests (1.092 s), including the three new tests. No production crash/concurrency guarantee follows.

Raw [result](r03_inheritance_2026-12-08.json) SHA-256 `e5f7b070ea87f89f63054249010ecddd74c6aff5145b54e8763bf43e2fb0d19b`. [SQLite archive](r03_inheritance_2026-12-08.sqlite) SHA-256 `e2802b5ba4297878317a5e89e5c54f4ee7031945e81f966045a4c8e14fac6bb5`. Preserve the archived database unmodified; copy it for subsequent exploration.

## Observations

Held-out correct predictions (three per route):

| Condition | Calculate | Recall | Search | Total |
| --- | ---: | ---: | ---: | ---: |
| Recipient before transfer | 3 | 3 | 0 | 6/9 |
| Good donor alone | 0 | 3 | 3 | 6/9 |
| Corrupt donor alone | 0 | 0 | 0 | 0/9 |
| Good first, selective | 3 | 3 | 3 | 9/9 |
| Good first, always | 3 | 0 | 0 | 3/9 |
| Good first, never | 3 | 3 | 0 | 6/9 |
| Corrupt first, selective | 3 | 3 | 3 | 9/9 |
| Corrupt first, always | 3 | 3 | 3 | 9/9 |
| Corrupt first, never | 3 | 3 | 0 | 6/9 |
| Centralized joint classifier | 3 | 3 | 3 | 9/9 |

Selective branches accepted the good artifact and retained the recipient's calculate artifact ID in both orders. Always-adopt ended with the last incoming artifact; its temporary corrupt-first state lost recall until the second adoption. Original branches remained unchanged. Rejected candidates and exact per-transition development scores are retained.

## Interpretation and limits

The experiment verifies lineage-aware capability adoption, composition and persistence in this narrow integration. It does not establish a general advantage of modular learning: the centralized reference tied selective adoption, the test split is tiny, and the corrupt donor is deliberately obvious. Fixed policies, externally specified scores and classifiers do not demonstrate autonomous strategy selection, continued learning, emergent collective capabilities or evolving cognitive architecture. The registry is local to one database. Candidate persistence and activation are separate transactions; interrupted and concurrent activation were not independently tested.

## Live backend and next question

Live model integration remains unverified. Local `/v1/models` probes found Ollama models primarily for embeddings and a llama-server model blob ID; chat suitability was not established. Ollama `/api/show` listed embedding capability for all eight models and tools/thinking for Harrier variants, without completion capability. The local port 18500 returned HTTP 401; `CONTINUUM_API_KEY` was absent. No credentials were retrieved, no new model loaded and no completion call made.

Next: verify an operator-authorized chat endpoint. Test whether a model can choose useful developmental actions when multiple plausible options compete, under varying experience and uncertainty. Compare with fixed/random policies under comparable budgets. Retain exploratory branches without imposing the pilot's no-regression rule as a universal developmental objective. Avoid further classifier-only extensions unless they directly support this question.
