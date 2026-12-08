# Capability acquisition workbench

Status: executed local integration prototype; real model decision backend not yet exercised.

## Direction

Continuum should reuse established learning mechanisms rather than reproduce them as a research objective. The research target is the organization of persistent, individually evolving cognitive systems that can choose, acquire, evaluate, compose and exchange capabilities.

## Initial prior-art selection (2026-12-08)

| Candidate | Relevant mechanism | Decision |
| --- | --- | --- |
| [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954), [implementation](https://github.com/jennyzzt/dgm) | Archive of self-modified agents and empirical evaluation | Adapt the lineage and candidate evaluation concept; do not adopt the coding benchmark or its selection objective as a universal developmental rule. |
| [Voyager](https://arxiv.org/abs/2305.16291) | Executable skill accumulation and feedback-driven exploration | Adapt persistent executable capabilities and experience feedback; its environment-specific curriculum is not a core dependency. |
| [Avalanche](https://github.com/ContinualAI/avalanche) | Continual-learning strategies, evaluation and dynamically expandable models | Candidate learning backend for neural plasticity; do not reimplement these algorithms. |
| [PEFT](https://huggingface.co/docs/peft/package_reference/hotswap) | Loadable, replaceable and trainable adapters for supported models | Candidate backend for LLM parameter plasticity; compatibility with the actual base model and runtime needs verification. |
| [scikit-learn](https://scikit-learn.org/) | Existing text feature hashing and logistic regression | Directly reused in the first workbench to exercise the capability lifecycle without implementing a learning algorithm. |

This is a first-pass review of published documentation and research descriptions, not an exhaustive code audit or a claim that the combination is novel.

## First integration slice

An external decision backend observes a deliberately simple task-routing system. It may keep the existing configuration or request training and attachment of a new classifier. The training algorithm is an existing library implementation.

The workbench records the proposal, development scores, candidate state and parent revision in a local content-addressed SQLite archive. It selects a candidate only if development accuracy improves without any class regression; otherwise it retains the parent while preserving the candidate. This is a local experiment rule, not a general requirement that all future development must improve a score.

The decision interface is an injected callable, with an optional OpenAI-compatible HTTP implementation. The model receives development scores and a bounded action catalogue; it does not choose external endpoints, credentials or execute arbitrary code. The resulting component is stored as numerical coefficients and metadata in JSON, not an executable pickle.

The prototype has a fixed component type and action catalogue. It does not invent architectures, execute routed tools, learn continuously, exchange capabilities with another agent or maintain an autonomous life cycle. The root fallback always predicts recall. The fixture always requests learning. There is no claim of agent intelligence or classifier quality from this demonstration.

## Reproduction

From the repository root, with NumPy and scikit-learn installed:

```sh
python -m pip install numpy==2.3.5 scikit-learn==1.8.0
python -m unittest discover -s tests -v
python -m continuum.workbench --db workbench.sqlite
```

For a real OpenAI-compatible server (replace the base URL and model identifier with the operator's actual configuration):

```sh
python -m continuum.workbench --db workbench.sqlite --endpoint http://127.0.0.1:8000/v1 --model YOUR_MODEL_ID
```

For an authenticated endpoint, supply CONTINUUM_API_KEY through the environment. The model must return the requested JSON object. No live endpoint was available in the execution environment; only the request/response parsing was tested with a mock.

## Evidence

Code revision: 61f8076ff98a086703bf9a5031bb4a6cf5e8a11fee3c23ac371a998a6b2e5173.

Local environment: Python 3.13.5, scikit-learn 1.8.0, NumPy 2.3.5, CPU.

Four tests passed:

- Acquisition, persistence and restoration of the trained component and parent state.
- Retention of the original on a keep proposal and rejection of an unknown action.
- Rejection of a missing parent and detection of a changed revision body.
- Mock model protocol request/response.

The scripted demonstration uses 24 training phrases, 6 development phrases and 9 separate test phrases. The test phrases are simple, with vocabulary overlapping the training examples; this is a lifecycle smoke test, not a meaningful generalization benchmark.

| Route | Before (correct/total) | After (correct/total) |
| --- | ---: | ---: |
| Calculate | 0/3 | 3/3 |
| Recall | 3/3 | 3/3 |
| Search | 0/3 | 3/3 |

Development scores: (0, 1, 0) before, (1, 1, 1) after. The candidate was selected and restored from the database.

Root: bd98caed9605414f72b48e60e2eb5ca7f627c2f79885662f0a5c2d27de7e8a83

Candidate: e6448f39e1a8708c313e8f7e7eec1de11a4cf9c899f921a91ac1717feb849355

The retrieved repository sources matched the locally executed copies by ASCII byte length and FNV-1a checksum:

| File | Bytes | FNV-1a |
| --- | ---: | --- |
| continuum/workbench.py | 7367 | 2a6ee164 |
| tests/test_workbench.py | 2771 | 203997fa |

Local SHA-256: workbench a31daf9f445d283ae5598f4156192b526be8ea2fdbc43cebcfac707ff584201e; tests bdf68c281df0e8d3fff74c63a706bc2286aed44480803a1d82dcb4881d5383dc.

## Next research step

Run the workbench with an actual model backend. Extend the decision/action contract to support a choice between different existing learning mechanisms, attaching and removing independently versioned capabilities, and adopting an artifact acquired by a different branch. Evaluate against fixed-policy and fixed-capability baselines, with development and held-out tasks separated.

The open issue of the previous R02/R04 pilot's exact source equivalence is unchanged. This workbench does not depend on that pilot's results.
