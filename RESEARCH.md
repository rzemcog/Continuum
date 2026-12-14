# Research programme

Status: initial R01 experiment completed ([results](experiments/R01.md)); R02/R04 have an initial locally executed [pilot](experiments/R02_R04.md), with an exploratory R03 merge baseline; R03–R06 remain open.

The questions below are independent research threads, not a mandatory implementation sequence. Revise protocols before execution when a confound or missing control is identified; record the reason.

## R01 — Continuity and lineage

Question: can an experimental entity resume from persisted state and produce independently evolving descendants?

Start with a deterministic, local, Python-only state machine. Persist explicit state and events, restore across process boundaries, fork from a recorded state, and apply divergent events.

Controls and checks: compare uninterrupted and interrupted execution; verify identical state under identical inputs; confirm that a child's writes cannot mutate its parent or siblings; reconstruct ancestry and verify inherited state. Test interrupted writes and invalid references.

Limit: this tests state continuity, not personal identity or cognitive continuity.

## R02 — Experience-induced differentiation

Question: does independent experience produce durable, useful behavioral differences between initially equivalent agents?

Give matched agents distinct experience distributions, then evaluate them on common held-out tasks and tasks specific to each experience distribution. Keep initial model, resources, and experimental conditions matched; counterbalance experience assignments and repeat with multiple seeds.

Measure specialization, transfer, retention, error correlation, and diversity of solutions. Compare with agents that receive identical experience and agents that use no persistent experience.

## R03 — Selective collective inheritance

Initial controlled integration pilot: [persistent capability inheritance](experiments/R03_INHERITANCE.md). Broader selective inheritance and collective organization remain open.

Question: can agents benefit from each other's experience without losing useful differentiation?

Compare isolated agents, unrestricted shared memory, and selective retrieval or adoption using the same experience pool. Preserve provenance and conflicting observations. Evaluate individual and collective performance, unique discoveries, error correlation, and loss of specialization.

Resource-match communication and inference budgets against independent and single-agent baselines. Do not equate agreement with correctness.

## R04 — Parameter plasticity

Question: can small learned components acquire useful new abilities from sequential experience while retaining prior capabilities?

Use a small reproducible neural task and compare frozen parameters, sequential updates, and at least one retention mechanism. Separate training data from evaluation data. Measure adaptation, forgetting, transfer, and compute cost over multiple task transitions and seeds.

Start with a small network whose parameters can be trained locally. Do not infer the feasibility of training a large inference-quantized model from these experiments.

## R05 — Structural plasticity

Question: can a cognitive component grow, split, merge, or be replaced while preserving or extending its capabilities?

Start with a modular small network. Compare a structural change against a fixed-topology control with comparable training and parameter budgets. Record the architecture, parameter initialization, transfer mechanism, routing, and optimizer state.

Measure behavior immediately before and after the change, subsequent learning, retention, and resource cost. Preserve failed variants and report which changes require retraining.

## R06 — Open-ended organization

Question: can branching and recombination yield useful forms of organization that were not enumerated in advance?

Defer the experimental protocol until the earlier mechanisms provide a working substrate and a credible way to distinguish novelty from random variation. Maintain a diverse archive rather than imposing a single global fitness score. Compare against fixed-architecture and random-search controls.

## R07 — Plasticity of developmental mechanisms

Question: can an experimental intelligence formulate, test, retain, revise or abandon the mechanisms through which its cognitive organization changes?

Treat developmental mechanisms as experimental objects with provenance and independently restorable versions. Compare an intelligence's proposed changes to an unchanged mechanism under comparable conditions and budgets. Let the participant formulate research questions and criteria before observing outcomes; retain measurements and negative results independently of its interpretation. A proposed mechanism may be investigated without committing the active lineage to it.

The initial [model-directed laboratory](experiments/LAB.md) records mechanism proposals but cannot execute them. The [R07 control pilot](experiments/R07_CONTROLS.md) executes a bounded, versioned family of donor-selection rules and demonstrates measurable acquisition/retention trade-offs against fixed and random controls. A separate [participant interface](experiments/R07_PARTICIPANT.md) implements proposal, validation, freezing and evaluation with a fresh holdout; its scripted tests pass. The [first live trial](experiments/R07_LIVE.md) executed a participant-authored rule that matched selective control choices across all 60 scenarios. Iterative revision, improvement and broader mechanism synthesis remain open. Operator-controlled resource limits, external authorization and isolation are outside the participant's modification authority.

## Evidence record

Every reported experiment should identify its hypothesis, code revision, environment, inputs, random seeds where applicable, baselines, measurements, raw result locations, limitations, and conclusions. Distinguish proposed, running, completed, and inconclusive experiments. Do not describe unexecuted tests as evidence.

The initial R01 experiment is complete. A small controlled learning experiment combining R02 and R04 has been executed locally. Exact repository reproduction is pending verification. R03 recipient-side inheritance and R07 developmental rule controls now have executable pilots. A live participant has proposed and evaluated a rule with no improvement over the selective control. The next question is whether it can interpret outcomes and revise or abandon the rule, after checking that the decision space permits meaningfully distinct behavior. Other threads can proceed independently. No claim about emergent intelligence follows from passing these experiments.
