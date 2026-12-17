# R09: independent capability exchange and contract matching

Date: 2026-12-17. Status: completed deterministic pilot.

## Hypothesis and implementation

Independently persisted participants can acquire and compose immutable functional capabilities from external archives while retaining their local capability and distinct revision history. Selective acquisition may reduce unnecessary imports relative to unrestricted exchange. This pilot tests the substrate and a contract-based control, not autonomous need inference.

Source revision: `f1ad3f3eee1792ef7c651b1a0b2c13f89476a237f6a0e17d5505d36567fd31c2`. Implementation: `continuum/exchange.py`; tests: `tests/test_exchange.py`. Windows, CPython 3.14.6 (AMD64), SQLite 3.50.4; no live model calls.

Export preserves artifact content, source revision identifiers and parent links, and experience provenance. Import verifies the package digest and structural lineage, rejects malformed components, and validates newly inserted artifacts inside the SQLite transaction. Adoption is separate from import. A regression test covers rollback after post-insert validation failure, and another covers malformed components.

## Protocol

Two donors learn group-sum capabilities keyed by region and category. Twenty separately persisted recipients cover four task profiles (status or category filter crossed with region or category aggregation) and five acquisition policies. Each recipient learns its local filter from examples. Each offer catalog contains the two donor capabilities, their program metadata, artifact identifiers, package digests and payload sizes. Each profile has one relevant and one irrelevant offer.

Isolation receives no offers; fixed selective uses the known required capability name; unrestricted imports both offers; random one imports one offer using Python's random.Random(92017 + task index); contract matcher selects an exact missing operation using an experimenter-authored executable goal program and the local program. Selective, random and matcher have the same one-package budget. Unrestricted is a higher-volume reference, not a byte-matched control.

Selection is fixed before generation of the 12 held-out cases for each profile, using random.Random(93017 + task index). Identical profile cases are used across policies. Composition is scripted when the required capability is present. Retention is evaluated separately from composite-task success. Communication is measured as canonical UTF-8 package and catalog payloads, excluding transport overhead. The catalog is 649 bytes per non-isolated recipient.

## Results

| Policy | Composite cases | Retention cases | Packages | Irrelevant imports | Package bytes | Catalog bytes | Distinct active capability sets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Isolation | 0/48 | 48/48 | 0 | 0 | 0 | 0 | 2 |
| Fixed selective | 48/48 | 48/48 | 4 | 0 | 13,754 | 2,596 | 4 |
| Unrestricted | 48/48 | 48/48 | 8 | 4 | 27,508 | 2,596 | 2 |
| Random one | 24/48 | 48/48 | 4 | 2 | 13,754 | 2,596 | 4 |
| Contract matcher | 48/48 | 48/48 | 4 | 0 | 13,754 | 2,596 | 4 |

The contract matcher made exactly the same selections as fixed selective in all four profiles. Both matched unrestricted composite success while importing half the package payload, with 16,350 versus 30,104 total payload bytes. Diversity here counts distinct active capability sets; it does not measure cognitive or behavioral diversity. The observed random baseline is one deterministic seeded realization.

## Evidence and reproduction

- [Raw JSON](r09_exchange_2026-12-17.json)
- [SQLite archives](r09_archives_2026-12-17/): two donor and twenty recipient databases; file-specific SHA256 digests in the JSON.
- JSON SHA256: `6dc7fb3f354f426f4bd82499c4587f16cd6bccc3dcfcc9430361932bd73cbe6e`.

Run from the repository root with fresh output paths:

```powershell
python -m continuum.exchange --archive-dir .scratch/r09-reproduce/archives --json-out .scratch/r09-reproduce/result.json
```

Two fresh runs produced byte-identical result JSON and all 22 SQLite archives. Independently checked the copied evidence against both runs and the recorded hashes: 22/22 matched, every SQLite integrity_check returned ok, and every foreign_key_check returned zero rows. The result records unchanged donor archive hashes before and after export and exchange, external source revisions in all recipients, and selections frozen before holdout generation.

Eleven exchange tests, all 34 repository tests, five R01 regression tests and compileall passed. Environment caveat: in the Windows sandbox, tempfile.TemporaryDirectory calls os.mkdir with mode 0700, yielding directories inaccessible to the process and causing SQLite open and cleanup failures. The tests used a runner-only shim mapping os.mkdir mode 0700 to 0755. No repository test source or filesystem ACLs were changed to bypass the issue. Unmodified test execution inside this sandbox is not established by these runs.

## Interpretation and boundaries

Independent archive exchange, retained local capabilities, and provenance-preserving composition are demonstrated on this substrate. The exact-step matcher is not participant-originated planning: it receives the executable goal from the experimenter. The required composition is also scripted. Four closely related profiles and twelve cases per profile do not establish broad generalization. The DSL and its available operations remain fixed. Transport consists of local files and in-process package objects; concurrent processes and network transport are untested. Hashes and structural lineage checks verify content and internal consistency, not authenticated origin. There are no digital signatures or trusted key registry; the recipient preserves a compact revision chain rather than importing source revision bodies.

## Next question

Can a participant infer a missing capability from task descriptions or examples, without an executable goal program supplied by the experimenter, and select and compose useful offers before a fresh sealed holdout? Compare participant-originated plans with fixed metadata heuristics, random choice, unrestricted exchange and isolation. Vary labels, task families, seeds, decoy and ambiguous offers; distinguish the participant's proposed plan from scripted execution. Hold budgets constant for selective comparisons, record failures and retention, and introduce live model trials only after the control protocol can distinguish model decisions from hard-coded heuristics.
