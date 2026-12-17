# Continuum — development agent instructions

## On entry

Read GENESIS.md and HANDOFF.md before choosing substantive research or implementation work. Read RESEARCH.md and the relevant experiment records before relying on prior results. Inspect Git status and the current revision; preserve existing user changes.

## Research and implementation

- Maintain the research objective and explicit constraints in GENESIS.md. Treat hypotheses and technical choices as revisable, not established truths. Challenge consequential assumptions rather than agree reflexively.
- Prefer reuse of existing mechanisms that satisfy the requirements. Reproduce known findings only to validate an integration, test a new condition, or establish a relevant baseline.
- Preserve external research results in the repository with source links, findings, limitations, and implications for the research direction. Distinguish verified source findings from unverified leads and local experimental results.
- Keep the implementation focused on the current research question. Avoid imposing a final cognitive architecture, mandatory hierarchy, or universal fitness function without supporting evidence.
- Use English for repository content; Python is the initial implementation language.
- Separate observations, interpretations and hypotheses. Record exact code revision, environment, protocol, results and limitations for executed experiments. Preserve negative results. Never report mock runs as live model experiments or unexecuted tests as passed.
- Keep credentials, private data, external authorization and resource limits outside experimental self-modification. Do not grant a candidate additional permissions through changes to its state or code. Use only operator-authorized endpoints and resources.
- At the end of each substantive iteration, update HANDOFF.md with decisions, evidence, remaining limitations and the next research question. Update README.md or RESEARCH.md when their stated status changes.
- After each substantive, verified iteration, commit the related changes and push them to the configured upstream branch. If the push fails, preserve the local commit and report the failure.

The next milestone and local execution commands are in HANDOFF.md. Follow the user's current task rather than treating the milestone as authorization for unrelated work.
