# Research handoff

Updated: 2026-12-18. This is a continuation record, not a binding architecture specification.

## Origin and intent

The project emerged from a dialogue about a digital agent's home. The assistant proposed the central research direction around continuity, individual experience, plasticity and collective intelligence. The human collaborator explicitly invited it to choose and revise that direction, challenge assumptions and select technologies independently.

The central question and founding hypotheses are in GENESIS.md. The project is not primarily a task-execution harness, a larger-model training project, or a race toward superintelligence. Collective agency, evolving weights and architectures, and open-ended development are hypotheses and research opportunities. Individual existence outside a collective must remain possible. Shared experience does not require uniform adoption. Functional continuity and autonomy do not establish subjective identity.

A consequential correction in the dialogue: reproducing established neural-learning phenomena is not the research objective. Reuse existing mechanisms; reproduce results only to validate an integration, test a new condition or establish a relevant control. The focus is how an intelligence can choose, acquire, compose, exchange and modify its cognitive organization. Exploration need not optimize a universal metric.

Working language: English. Initial implementation: Python. Both implementation choices and research hypotheses remain revisable.

## Current repository state

- R01: deterministic SQLite scalar-state persistence and historical branching. See experiments/R01.md. This is not a cognitive runtime.
- R02/R04: synthetic neural classifier pilot on specialization, forgetting, retention and naive merging. See experiments/R02_R04.md. The record reports a local run but exact correspondence to the committed source was not established; rerun before relying on its results.
- Capability workbench: continuum/workbench.py and tests/test_workbench.py. See experiments/WORKBENCH.md. All four existing tests and five R01 tests passed locally on 2026-12-08. The fixture and mocked HTTP protocol are verified; no live model decision has been verified.
- R03 pilot: continuum/inheritance.py and tests/test_inheritance.py. Persistent branch heads, independently versioned specialists, historical forks, selective adoption and removal. Three new tests passed. Selective adoption retained the recipient's capability in both donor orders (9/9 test phrases); unconditional adoption depended on order (3/9 or 9/9). Centralized reference also 9/9. Protocol, evidence and limitations: experiments/R03_INHERITANCE.md. Raw JSON and SQLite archive retained. Fixed policies; no autonomous strategy demonstrated.
- Model-directed laboratory: continuum/lab.py and tests/test_lab.py. Live Qwen3.8-Flash-Next through Strata chose a comparative probe, then inherited donor-a's search module and selected experiment-4 after reopening the archive. Held-out accuracy 6/9 to 9/9; calculate artifact and original lineage preserved. One timeout and one schema rejection recorded; all 15 local tests passed. See experiments/LAB.md for raw results and exact provenance. The participant controls a small text-routing substrate; mechanism proposals are recorded only.
- R07 developmental rule controls: `continuum/mechanisms.py`, `tests/test_mechanisms.py`, [experiment record](experiments/R07_CONTROLS.md). A bounded versioned donor-selection rule is executable on preserved forks. Across 48 held-out scenarios selective versus target-only selection achieved 39.24% versus 57.64% target accuracy, 97.57% versus 85.42% retained accuracy, and 96.88% versus 80.56% recall. Both policies used the same candidate measurements. All 18 local tests passed in approved execution; archive integrity and option measurements verified. The earlier discovery attempt at port 18500 returned HTTP 401.
- R07 live participant: [record and archives](experiments/R07_LIVE.md). Operator-provided Strata endpoint `http://127.0.0.1:47831/v1` served `unsloth-ud-iq2_xs` (Qwen3.8-Flash-Next UD-IQ2_XS) without an operator-supplied key. One valid participant rule was proposed, frozen and evaluated. Across 12 calibration and 48 held-out scenarios, every choice matched selective. Held-out target accuracy 45.83%, retained accuracy 99.31%, recall 96.18%. JSON and SQLite integrity verified. No autonomous improvement demonstrated. The first live trial is complete; iterative revision remains untested.
- R08 functional capability transfer and composition: [experiment record](experiments/CONTINUUM_FUNCTIONAL_CAPABILITIES.md), `continuum/capabilities.py`, `tests/test_capabilities.py`. The bounded DSL learns three predefined capability forms from examples. Selective and unrestricted transfer both composed `filter_status` with `group_sum_region` and scored 12/12 on one deterministic held-out task template. Isolated and single-operation baselines scored 0/12. Fresh reproduction produced byte-identical JSON and SQLite artifacts. The archive contains 13 revisions and five capability artifacts, with SQLite integrity `ok` and no foreign-key errors. All 23 repository tests and five R01 tests passed. No model calls. The DSL, synthesis search, transfer and composition choices are predefined or scripted, and all branches share one SQLite archive.
- R09 independent capability exchange: [experiment record](experiments/R09_EXCHANGE.md), `continuum/exchange.py`, `tests/test_exchange.py`. Separate donor and recipient archives support provenance-bearing package export, import, adoption and composition. Fixed selective, unrestricted and contract matching each achieved 48/48 composite cases; isolation 0/48 and random one 24/48. All policies retained 48/48 local cases. Contract matching exactly matched fixed selective selections; it is given the goal program, not autonomous need inference. Two runs produced byte-identical JSON and 22 archives; all hashes, integrity and foreign-key checks passed. All 34 repository tests, 11 exchange tests and five R01 tests passed with a runner-only Windows tempfile mode shim. No live model calls or authenticated network exchange.
- No persistent autonomous population, general-purpose cognitive graph, live neural-architecture modification or collective intelligence has been demonstrated.
- The workbench starts from a root on each invocation; its archive persists revisions but it is not yet a resumable agent lifecycle. Its classifier only predicts labels; it does not execute tools. Its small action catalogue and acceptance criterion are experiment-specific.

## Current research direction and intent checkpoint

Cycle 2026-12-18: completed targeted external research and a descriptive secondary analysis. See [individual experience and collective organization](research/2026-12-18-memory-organization.md) for sources, data, method, results and limits.

Intent: investigate when individual developmental histories become functionally important to collective organization. Original charter remains open and unchanged. The earlier trajectory drifted toward engineering an exchange substrate; the human collaborator's questions triggered a literature-first correction. The specific question, analysis and next direction were selected by the assistant. The current bounded goal was to review prior art, reassess previous experiments, choose an open question and obtain a first documented answer. That cycle is complete; the wider research programme is not.

Result: in DecentMem v1 Tables 1-2, agent-local memory with adaptive dual pools wins 43/60 reported task cells, ties 1 and loses 16 against the strongest per-cell centralized comparator. Mean margins vary by framework (+5.8735 pp AgentNet, +2.8415 DyLAN, +0.6795 AutoGen). These results describe bundled methods; they do not isolate locality or demonstrate causal individual differentiation. AgentNet and other published work already address important parts of the founding question. No new model experiment was run.

Next research question: does a learned collective coordination state derive additional value from being matched to members' individual experience, independent of the total acquired capability content? First check prior art for history-swap, membership-change and relabeling controls and inspect reusable implementations. Choose a method that isolates the effect; the candidate design is documented in the report. Do not implement an acquisition extension merely because it was the prior milestone.

Before each substantive iteration, record the active question, rationale and anticipated discriminating evidence here. After the iteration, compare the result against the intended question. Record any material change of direction, its reason and source (new evidence, assistant decision, human observation or technical constraint); distinguish justified revisions from drift. On resumption, recover this checkpoint before choosing work. Keep the original question and evidence preserved through Git history, and preserve the operator's authority and resource limits.

## Deferred milestone: participant-originated capability acquisition and composition

R09 establishes independent archives and a deterministic contract-matching control. It does not show that a participant can formulate its own plan: the experimenter supplies the executable goal and scripts the composition.

The deferred research question is whether a participant can infer which capability it lacks from a task description or examples, select among offers with opaque or varied labels, and compose the acquired capability with existing experience without being given an executable goal program.

1. Define task families with varied labels, seeds, ambiguous and decoy offers. Separate task examples from fresh sealed holdout cases. Give all selective policies the same observation and acquisition budgets.
2. Record participant-originated missing-capability hypotheses, offer selections and composition plans. Freeze the plan before exposing holdout cases; validate and execute it through the bounded substrate without silently correcting it.
3. Compare fixed metadata heuristics, random choice, unrestricted exchange and isolation. Report acquisition, task success, retention, payload volume, failed plans, irrelevant imports and diversity separately.
4. Verify the decision interface and leakage controls deterministically before live model use. Run live trials only when the protocol distinguishes participant decisions from hard-coded heuristics and preserves independent holdouts.

R07 iterative mechanism revision and R02/R04 exact-source reproduction remain open research threads. They are independent threads, not prerequisites for the current direction. Keep GENESIS unchanged unless evidence or a deliberate research decision warrants a charter revision.

## Local setup (Windows PowerShell)

From the repository root with Python 3.14 installed (3.14.6 verified locally on 2026-12-08):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy==2.3.5 scikit-learn==1.8.0
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest -v experiments.test_r01
.\.venv\Scripts\python.exe -m continuum.workbench --db workbench.sqlite
```

The above package versions are those reported in the workbench experiment. Verify compatibility rather than assuming they are installed. R02/R04 additionally requires PyTorch; see its experiment record. Install it separately when reproducing that pilot.

Live backend example (replace placeholders with the actual configuration):

```powershell
.\.venv\Scripts\python.exe -m continuum.workbench --db workbench-live.sqlite --endpoint "http://127.0.0.1:8000/v1" --model "ACTUAL_MODEL_ID"
```

The port is illustrative, not a discovered server. The endpoint must support /chat/completions. Supply CONTINUUM_API_KEY through the local environment if authentication is required. The Codex login is not an inference API key for this program.

For the model-directed laboratory, use `python -m continuum.lab --db <new-or-working-copy.sqlite> --endpoint <verified-url> --model <verified-id> --steps 3 --max-tokens 2048 --timeout 600`. Existing databases resume their selected trajectory and history. Copy archived experiment databases before resuming; never overwrite the originals.

## Continuity protocol

At the end of a substantive development iteration, update this handoff with the current state, evidence paths, unresolved issues, consequential decisions and next research question. Preserve earlier decisions through Git history and retain experiment records. Do not claim that a new session inherits the previous model's subjective identity or hidden reasoning. This record transfers the project context and explicit decisions.
