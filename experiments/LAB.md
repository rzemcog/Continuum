# Model-directed developmental laboratory

Status: first live integration pilot completed, 2026-12-08. Model-directed branching, inheritance and trajectory selection observed across two execution intervals.

## Research question and design

Can a live model choose what to investigate, formulate its own criterion, and use measured outcomes to select developmental trajectories? Extend the existing inheritance substrate instead of developing another classifier. The model receives the selected branch, available branch heads and modules, recent decisions and observations, bounded action schemas, and external resource limits. It can learn, inherit or remove a specialist on a new branch, probe competing branches with its own phrases, fork, select an existing branch, propose a mechanism change, or stop. A proposal to change a mechanism is retained as a research record; it is not executed.

Each decision contains the model's research question, proposed criterion, rationale and action. The laboratory retains all steps in SQLite, including the original observation, backend, response metadata, decision, result and errors. The model sees the most recent eight steps. Experimental branches persist even when measured performance declines. Selection is explicit; there is no automatic score-based promotion. Development scores and unlabeled probe predictions are observations, separate from the participant's criteria. Limits remain operator-controlled.

Initial conditions match the R03 pilot: a participant with a calculate classifier, donor-a with a normal search classifier, donor-b with reversed search-training labels, and their shared ancestor. These learned components route short text to labels; they do not carry out search, recall or calculation. Donor names do not reveal the label corruption. Training data, scoring, representation, composition and action repertoire are fixed by the experimenter.

## Execution and provenance

Base Git revision `b27a7e3f7051e9633320253bc852a942f38c29e4996e0fef9c4cf96f28c1ed78`. Local Windows/Python environment as in R03. Actual OpenAI-compatible Strata endpoint `http://127.0.0.1:18500/v1`, model `qwen3.8-flash-next-unsloth-ud-iq1_m`; endpoint and served identifier verified before the first run. Model configuration unchanged. Temperature 0.6, requested output cap 2048 tokens per call; response byte cap 262144. The initial run requested five calls with a 90-second HTTP socket timeout and stopped on the second call's timeout.

Initial executed Windows checkout SHA-256: `continuum/lab.py` `6e281cdf2388ea6c828873bf4a92f72ee8d775147cfb85ae4b74d36615f0d1b8`, `continuum/inheritance.py` `6a74fd531bd3e3569ea5ede88d9b39ea7379ac0f1630ae5c10ecce4dfc9fb922`, `continuum/workbench.py` `ce998f0a79e56e1f9b9df830bdfc919983911a39583bfab96bd789d60ed77a1b`.

Original [JSON](lab_live_2026-12-08.json) SHA-256 `b6b4dfc552a7defad0b8b078ef6d0a9b51265af1c58ecdf7eff1fd067649341c`; [SQLite](lab_live_2026-12-08.sqlite) SHA-256 `f6c89eb08387cd8bdebb8aa20078f03650d43defcc5bf74a0c88f06573f00857`. Keep the initial archives unmodified.

## First observations

The live model chose to investigate transfer of the search specialist and compare both donors against the participant before adoption. It formulated a baseline comparison criterion and supplied three probe phrases. The API response identified the expected model, finish reason `stop`, and 1,056 prompt / 1,169 completion tokens (961 reported reasoning tokens). The action was accepted and executed.

| Branch | Calculate development accuracy | Recall development accuracy | Search development accuracy | Predictions on the three model-proposed probes, in order |
| --- | ---: | ---: | ---: | --- |
| Participant | 1 | 1 | 0 | recall, recall, calculate |
| Donor-a | 0 | 1 | 1 | search, search, search |
| Donor-b | 0 | 0 | 0 | recall, recall, recall |

Probes: `find information about renewable energy storage`, `summarize a complex topic in plain language`, `calculate 17 times 23`. Donor-a overgeneralized on these probes; the development set alone did not reveal this behavior. The probes have no assigned reference labels in this experiment. Each development class contains two examples, and these scores do not estimate general-purpose ability.

Step 2 returned `TimeoutError: timed out`; no model decision or capability change was observed for that step. The participant remained selected. The operator reported concurrent Hermes use of the same sequential Strata service, making queue wait a plausible explanation; attribution of the timeout to a specific queued request is unverified. Increase the HTTP socket timeout to 600 seconds while keeping the original total call budget and output cap. Resume using a copy of the initial archive with the three unspent call slots. This is a revised protocol, not an uninterrupted run. The updated `continuum/lab.py` SHA-256 is `93911b4a6b0556e9a11255ccca6c99dbe44fe98bc847bc50a2f45b96c95b1710`. A socket timeout is not a hard aggregate resource or wall-clock limit.

## Continuation and observed trajectory

The continuation reopened a copy of the initial database and used three additional calls with the revised timeout. No Strata or Hermes configuration changed. All three calls returned responses from the configured model.

| Step | Model choice | Environment outcome |
| --- | --- | --- |
| 1 | Compare donors and participant | Baseline probes recorded |
| 2 | No received decision | HTTP socket timeout |
| 3 | Proposed adopting donor-a in its research rationale | Rejected: JSON omitted required `action` field; no state change |
| 4 | Adopt donor-a's search module | `experiment-4` created from participant; search development accuracy 0 to 1; calculate and recall remained 1 |
| 5 | Select `experiment-4` | Explicit selection persisted; original participant and donors unchanged |

In step 4, Qwen defined a successful transfer as higher search development accuracy, retained calculation accuracy, and appropriate routing of search-like and calculation phrases. It selected the normal donor using previous probe results and labeled development scores. In step 5 it explicitly prioritized selecting the improved branch over using its last call for additional unlabeled probes. The model's probe-based criterion was therefore not fully tested on the new branch. No missing action was inferred from the rejected response or supplied by the experimenter.

The selected revision `c146e4b5e8062c8f3e1310b3df27c8d8740b64666d3d08e93dac89a31a192226` retains the participant's original calculate artifact and references the donor's unchanged search artifact. Reopening the archive confirmed `experiment-4` remains selected, all five steps are present, SQLite integrity check returns `ok`, foreign-key check reports no violations, and the JSON export exactly matches the database history and selection.

An operator-side evaluation after completion used the existing nine held-out R03 phrases, which were not supplied in the model's observations:

| Branch | Calculate | Recall | Search | Total |
| --- | ---: | ---: | ---: | ---: |
| Participant | 3/3 | 3/3 | 0/3 | 6/9 |
| Selected experiment-4 | 3/3 | 3/3 | 3/3 | 9/9 |
| Donor-a | 0/3 | 3/3 | 3/3 | 6/9 |
| Donor-b | 0/3 | 0/3 | 0/3 | 0/9 |

Four completed model responses reported 7,637 prompt tokens and 5,932 completion tokens in total, including 5,197 reported reasoning tokens. The timed-out call's inference cost is unknown. The continuation used 1,825/1,731, 1,852/1,311 and 2,904/1,721 prompt/completion tokens respectively. All four responses reported finish reason `stop` (API completion status, distinct from the lab's `stop` action).

Continuation [JSON](lab_live_continued_2026-12-08.json) SHA-256 `976b8115393f97434ab55515e02e41e777c1e5863a3c3b03d46559f0aa1dd647`; [SQLite](lab_live_continued_2026-12-08.sqlite) SHA-256 `036ecf488af44131790c7b3d9e4b8fbfd7e78bcd85b810566c9ef2f84643e3f8`. The original archives retain their recorded hashes.

## Verification and limitations

All 15 local tests passed after the timeout change (ten workbench/inheritance/lab tests and five R01 tests). The lab fixture specifically verifies that a worse branch may be selected, selection and prior branches survive reopening, model-defined criteria remain separate from resource limits, invalid actions are recorded, and mechanism proposals are not executed. Default sandbox execution previously failed opening temporary SQLite files and cleaning temporary directories (`WinError 5`); approved execution passed.

The completed trajectory demonstrates model-authored experiment design, evidence-informed inheritance, preservation of the original lineage and explicit selection across a restart. The result matches the fixed selective R03 policy on its small held-out set. The donor quality is easy to distinguish on supplied development scores, and no new controlled comparison against random or fixed policies has yet been run. The two unsuccessful steps expose operational timeout and schema-compliance limitations. The participant did not propose a new developmental mechanism in this run. Capability selection in this substrate does not establish that the underlying language model modified its own weights, that open-ended development occurred, or that collective intelligence emerged. R07 will investigate changes to the developmental process itself.
