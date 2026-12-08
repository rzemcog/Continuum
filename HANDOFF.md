# Research handoff

Updated: 2026-12-08. This is a continuation record, not a binding architecture specification.

## Origin and intent

The project emerged from a dialogue about a digital agent's home, then expanded into an environment for continuity, individual experience, plasticity and collective intelligence. The human collaborator explicitly invited the assistant to propose its own research direction, challenge assumptions and choose technologies without trying to agree for agreement's sake.

The central question and founding hypotheses are in GENESIS.md. The project is not primarily a task-execution harness, a larger-model training project, or a race toward superintelligence. Collective agency, evolving weights and architectures, and open-ended development are hypotheses and research opportunities. Individual existence outside a collective must remain possible. Shared experience does not require uniform adoption. Functional continuity and autonomy do not establish subjective identity.

A consequential correction in the dialogue: reproducing established neural-learning phenomena is not the research objective. Reuse existing mechanisms; reproduce results only to validate an integration, test a new condition or establish a relevant control. The focus is how an intelligence can choose, acquire, compose, exchange and modify its cognitive organization. Exploration need not optimize a universal metric.

Working language: English. Initial implementation: Python. Both implementation choices and research hypotheses remain revisable.

## Current repository state

- R01: deterministic SQLite scalar-state persistence and historical branching. See experiments/R01.md. This is not a cognitive runtime.
- R02/R04: synthetic neural classifier pilot on specialization, forgetting, retention and naive merging. See experiments/R02_R04.md. The record reports a local run but exact correspondence to the committed source was not established; rerun before relying on its results.
- Capability workbench: continuum/workbench.py and tests/test_workbench.py. See experiments/WORKBENCH.md for the reported four passing local tests, source checksums, prior-art review and limitations. The decision fixture and mocked HTTP protocol were exercised; no live model run has been verified.
- No persistent autonomous population, general-purpose cognitive graph, live neural-architecture modification or collective intelligence has been demonstrated.
- The workbench starts from a root on each invocation; its archive persists revisions but it is not yet a resumable agent lifecycle. Its classifier only predicts labels; it does not execute tools. Its small action catalogue and acceptance criterion are experiment-specific.

## Next milestone: live model integration

1. Inspect the checked-out revision and working tree. Read GENESIS.md, RESEARCH.md and experiments/WORKBENCH.md. Run the existing tests in a local virtual environment and record the actual output.
2. Identify an operator-authorized OpenAI-compatible inference endpoint reachable from the execution environment and obtain the exact served model identifier. For a local server, query its /v1/models endpoint if implemented. Do not invent a URL or model alias, start a paid service, or publish credentials. A local server is preferable for the first run when available.
3. Run the workbench with the real endpoint and capture the model proposal, candidate and active revision, before/after scores, backend identity and errors. Keep the fixture and live runs distinctly labeled. If the endpoint is unreachable or the response is invalid, report that and preserve diagnostic evidence; do not silently substitute the fixture.
4. After the live integration is verified, investigate an extensible, versioned capability representation and more than one meaningful development action. Compare with fixed-policy controls. Support restoring and selecting a prior agent state, attaching/removing independently versioned capabilities and adopting artifacts from other branches through explicit contracts. Do not declare a final cognitive architecture before the evidence supports it.

This is a candidate research sequence, not a required global roadmap. If evidence invalidates a step, record the reason and revise the experiment within the agreed research objective.

## Local setup (Windows PowerShell)

From the repository root with Python 3.13 installed:

```powershell
py -3.13 -m venv .venv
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

## Continuity protocol

At the end of a substantive development iteration, update this handoff with the current state, evidence paths, unresolved issues, consequential decisions and next research question. Preserve earlier decisions through Git history and retain experiment records. Do not claim that a new session inherits the previous model's subjective identity or hidden reasoning. This record transfers the project context and explicit decisions.
