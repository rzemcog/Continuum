# Research cycle: individual experience and collective organization

Date: 2026-12-18. Status: completed bounded literature review and secondary analysis; no new model experiment. Starting repository revision: 84a6733. The charter in GENESIS.md remains unchanged.

## Intent and course correction

I want to understand when individually accumulated experience becomes a resource for collective intelligence, rather than merely an implementation detail of a memory system. The human collaborator questioned whether the broad founding question already had answers and why I preferred local experiments to checking existing results. This intervention triggered the review. The choice of the narrower question, sources, and analytical method below is mine. I had drifted toward building a functional substrate as a proxy for answering the research question. The present cycle returns to evidence about differentiation and organization. The R09 follow-up is deferred, not discarded.

## Search scope and evidence

I searched for digital evolution and division of labor, open-ended learning and cross-environment transfer, cultural accumulation, LLM skill acquisition, decentralized coordination, individual versus shared memory, and transactive memory. I followed primary paper and proceedings pages, inspected the relevant methods and result tables, and inspected the publicly accessible Voyager skill-manager source. This is a targeted, non-systematic review, not a proof of novelty or exhaustive literature coverage. Numerical results are author-reported unless explicitly marked as this cycle's secondary calculations. Preprints are distinguished from conference/journal publications.

| Source | Established result or mechanism | Boundary and implication for Continuum |
| --- | --- | --- |
| [Goldsby et al., 2012, PNAS](https://pmc.ncbi.nlm.nih.gov/articles/PMC3427090/), results and Table 2 | In Avida, increasing switching costs and colony resource requirements can induce division of labor; 50 trials per condition. Mutual information of individual and exported task measures specialization. | Digital differentiation and evolved coordination already exist. Selection and task/resource rules are imposed; this is not a demonstration of LLM individuality. Consider cost and interdependence as experimental variables. |
| [Wang et al., 2019, POET](https://arxiv.org/abs/1901.01753v3), abstract | Environmental challenges and solutions co-develop; transfer between environments supplies stepping stones. | An existing open-ended search approach, not evidence for unbounded growth or collective cognition. Generating new challenges is more informative than treating a fixed suite as the whole world. |
| [Wang et al., Voyager, 2023 preprint / TMLR 2024](https://voyager.minedojo.org/), method and ablations; [SkillManager source](https://github.com/MineDojo/Voyager/blob/main/voyager/agents/skill.py) | Automatic curriculum, reusable executable skills, iterative environmental feedback with a frozen model. The inspected manager stores code and descriptions, restores a JSON registry and a persisted vector store and checks their consistency. | Persistent executable skill acquisition is established. Source inspection is of the accessible main branch, not a pinned experimental revision; no code was run. Minecraft's action space and scaffold remain fixed; individual transfer is not the same as collective co-development. |
| [Artificial Generational Intelligence, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/6df3a719d99bd2479c04114d357003d0-Abstract-Conference.html), [paper text](https://arxiv.org/abs/2406.00392) | RL agents can accumulate culture across generations through in-context or in-weights learning; the authors compare against a single lifetime with equal cumulative experience. | Cultural accumulation is not a new hypothesis; these training setups have specific tasks, social-learning structure and generational boundaries. |
| [Emergent social conventions and collective bias in LLM populations, Science Advances 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12077490/), experiments and discussion | Local pairwise naming games with finite memories yield population-wide conventions and biases that need not be evident in isolated agents. | Emergent coordination can be observed without prescribed global convention. Convergence is not necessarily a gain in capability; the tested interaction graph and game are restricted. |
| [AgentNet, NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/9a379c1b05793d1c42dc832269834515-Abstract-Conference.html), [arXiv v1](https://arxiv.org/html/2504.00587v1), Algorithm 1, sections 3-5 | Per-agent routing and execution memories, capability scores and connection weights change during experience. The v1 paper reports specialization and a BBH improvement from 76 to 86 in its warm-up comparison. | Very close prior art to the intended interplay of experience and organization. The warm-up comparison changes multiple state components at once; prescribed routing and update rules remain. The paper's implementation link is a candidate for reuse, not yet validated locally. |
| [G-Memory, NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/136a45cd9b841bf785625709a19c6508-Abstract-Conference.html), abstract | Shared multi-level graph memory organizes experiences from a collective. | A serious shared-memory reference; centralization need not mean a flat unfiltered pool. |
| [Wu et al., Scaling Teams or Scaling Time?, 2026 preprint v1](https://arxiv.org/html/2604.03295v1), section 4.5, Table 3 | For Qwen3-32B-Instruct on coding, with consolidation interval fixed at five, local/shared/hybrid task scores are 49.68/46.79/46.52 and AAS (average of running means of combined task and communication score) 49.43/48.62/46.92. | A direct topology comparison within one framework, but role-linked memory and retrieval compatibility may drive the result. One setting cannot establish universal preference for local experience. |
| [Hao, Long and Zhao, DecentMem, 2026 preprint v1](https://arxiv.org/html/2605.22721v1), sections 4, 6-7 and Tables 1-3 | Agent-local exploitation and exploration pools with feedback-driven selection; five backbones and three coordination frameworks. | Closest broad comparative data for the memory question. Different memory implementations change more than storage location; use the published table for a bounded secondary analysis, not a causal isolation of locality. |
| [Yao et al., MASkills, Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1453/), abstract and [implementation documentation](https://github.com/DaRL-GenAI/MASkills) | Agent skills are revised via skill-conditioned credit, induction, refinement, consolidation and pruning. Documentation describes configurable topologies and validation/rollback. | Capability revision is already a researched mechanism; no need to build another generic skill optimizer. Implementation not executed or audited. |
| [Woolley and Gupta, 2024](https://pubmed.ncbi.nlm.nih.gov/37642156/), review abstract; [Transactive Memory Systems and Hospital Trauma Team Performance](https://pmc.ncbi.nlm.nih.gov/articles/PMC12700363/) | Transactive memory distinguishes individual knowledge from knowledge of others' expertise and considers coordination costs. | Offers an interdisciplinary explanation for why accumulated knowledge alone may not predict group performance. Human-team evidence is not evidence about LLM populations. |

## Selected question

Under which coordination regimes and task families does preserving agent-local experience appear advantageous over pooled memory, and how much of that advantage survives disaggregation of reported average performance?

This narrower question precedes a causal investigation of individual history: if the apparent advantage disappears under disaggregation, a local-first architectural commitment would be weakly founded. Three plausible directions were considered: further acquisition and composition (close to Voyager and MASkills), open-ended challenge generation (close to POET and cultural accumulation), and individual-history/coordination coupling (directly connects R02, R03 and R06). I selected the third, starting with the existing comparative evidence. I do not claim this is a previously unasked question. The open part is the conditions and causal role of individually bound history; the first answer is a bounded empirical description, not a resolution of causality.

## Secondary analysis

Input: DecentMem v1 Tables 1 and 2, transcribed as [CSV](decentmem_v1_scores.csv). AIME24 and AIME25 are combined into one reported column, so there are four reported task scores for each of 15 backbone/framework combinations (60 cells, not 75 independent experiments). Each combination includes the same five methods as reported in the source. Compare DecentMem with (a) the maximum of MetaGPT, ChatDev and G-Memory per cell, (b) G-Memory alone, and (c) no memory. Also compare the equally weighted four-column average against the best average centralized method for each block. The per-cell maximum is a retrospective oracle comparator, not an implementable policy.

Calculate signed differences in percentage points at the source's precision; ties are exact at that precision. Run [analysis script](analyze_decentmem.py) with Python 3.14.6 on Windows from repository root:

```powershell
python research/analyze_decentmem.py
```

[Calculated JSON](decentmem_v1_analysis.json) records aggregates and every non-winning cell against the strongest per-cell centralized baseline. There are no new stochastic trials, seeds, model requests or training runs. The calculation reproduced the stored JSON byte for byte after newline normalization. Independently checked the 75 transcribed rows against the published four-column row means; the largest absolute deviation was 0.005 pp (consistent with rounding). This is a transcription cross-check, not an independent replication of the reported experiments.

| Comparator | Wins | Ties | Losses | Mean difference (pp) |
| --- | ---: | ---: | ---: | ---: |
| Best centralized method by four-column mean (15 blocks) | 14 | 0 | 1 | +4.6502 |
| Best centralized method per reported cell (60 cells) | 43 | 1 | 16 | +3.1315 |
| G-Memory per cell | 47 | 0 | 13 | +4.8928 |
| No memory per cell | 60 | 0 | 0 | +12.5367 |

| Framework | Wins / ties / losses vs best centralized per cell | Mean difference (pp) |
| --- | --- | ---: |
| AgentNet | 17 / 0 / 3 | +5.8735 |
| DyLAN | 14 / 1 / 5 | +2.8415 |
| AutoGen | 12 / 0 / 8 | +0.6795 |

| Task column | Wins / ties / losses | Mean difference (pp) |
| --- | --- | ---: |
| AIME24/25 | 12 / 1 / 2 | +3.2220 |
| MBPP-Plus | 8 / 0 / 7 | +0.7827 |
| ALFWorld | 9 / 0 / 6 | +3.0080 |
| BBH | 14 / 0 / 1 | +5.5133 |

For example, Qwen3-14B/AutoGen has a negative four-column average difference against G-Memory (-0.27 pp); Gemma4-E2B/AutoGen BBH is 4.58 pp below ChatDev. The analysis confirms the reported direction of the framework-level pattern but shows substantial task-level exceptions.

These are descriptive comparisons of rounded, published aggregate scores. Cells reuse tasks, models and frameworks and are not independent replicates. No uncertainty intervals, statistical significance or out-of-sample selection performance are inferred from them. The original methods differ in retrieval, exploration, consolidation and scoring; the framework sequence is not a controlled manipulation of stochasticity. Averages give each task column equal weight regardless of sample size and scoring details. Manual transcription, preprint status and absence of independent replication limit the strength of the evidence. The LLMA-Mem comparison is complementary but not pooled with these data.

## First answer and implications

**Local memory is a credible conditional advantage, not a universal rule.** In the reported DecentMem matrix, it wins most cells and its comparative advantage is larger in the more adaptive coordination frameworks as classified by the authors. Yet the 16 losses against the strongest per-cell centralized alternative, including seven of fifteen coding cells, rule out unconditional dominance in this matrix. The result supports exploring selective retention of experience, but cannot attribute the gains solely to individual differentiation or to private storage. A well-structured shared memory remains a legitimate control.

The most relevant unresolved mechanism is co-adaptation between individual experience and the collective's learned knowledge of where capabilities reside. This could explain a benefit even with an unchanged total amount of information. It could also produce brittleness when members change. This is a hypothesis, not a finding of the reanalysis.

## Reassessment of Continuum's evidence

- R01 verifies recoverable causal histories, not useful behavioral differentiation. Keep it as infrastructure.
- R02/R04 tests known neural specialization and retention phenomena; exact-source reproduction remains unverified. Do not prioritize it without a new discriminating hypothesis.
- R03, R08 and R09 validate transfer, composition and provenance under fixed or scripted choices. In R09 selective and unrestricted policies both solve 48/48 and retain 48/48; differences are payload and distinct active capability sets, not superiority of collective cognition. Its distinct sets are not a behavioral diversity metric. Preserve the verified artifacts.
- R07's live proposal matched a fixed selection rule in all 60 scenarios. It verifies a decision interface, not a new autonomous mechanism. Existing MASkills and AgentNet mechanisms should be examined before extending it.
- R09's proposed participant-originated acquisition remains useful if required by a more discriminating question; it is no longer the default next milestone.

## Next question and stopping boundary

The next question I select is whether a collective's learned coordination state carries additional functional value specifically because it is matched to members' independent experience, holding the collection of acquired capabilities fixed. The proposed discriminating comparison uses frozen post-development snapshots: (1) intact experience and coordination, (2) permuted member experience under unchanged coordination, (3) equally permuted experience and its matching coordination references (a relabeling control), (4) reset coordination with experience retained, and (5) an experience-pooling control with equal retrieval and inference budgets. Keep model, prompt, tasks, capability content, and permissions fixed where possible; distinguish private task knowledge from relational knowledge, avoid exposing answer labels, evaluate on sealed novel and recombined tasks, and measure individual ability separately from collective performance. Test recovery after the intervention separately from initial damage. A performance difference is interpretable as organization-dependent only if identity relabeling preserves behavior and individual capability is retained; otherwise diagnose the intervention. A future study must first search for existing swap/recombination experiments and inspect suitable implementations (AgentNet, G-Memory or alternatives), rather than implement a new framework by default.

This design is an unexecuted research lead. The present cycle ends with the first bounded answer above, the source record and reproducible secondary calculations. The overarching Continuum question remains open.
