# Introduction

Participatory budgeting allocates public funds through resident voting over candidate projects.
When ballots are only partially observed, a planner faces an elicitation problem: which additional
comparisons or approvals should be requested, and how close is the resulting allocation to the one
that complete ballots would choose? A second question is distributional: do elicitation choices
change how well small preference groups or supporters of rare projects are represented relative to
the complete-ballot allocation?

This paper asks **whose priorities remain uncertain after the vote** in a controlled study of
ballot elicitation. It belongs to the Active Inference Institute GNN program's GNN Research Study
series, which converts program proposals into verified local studies with explicit gates,
receipts and scope boundaries. The Pabulib library provides real participatory-budgeting ballot
data and analysis tools [@pabulib; @faliszewski2023pabulib], making it possible to anchor the study
in recorded ballots rather than a purely synthetic preference generator. We use all 20 Toulouse
2022 municipal district ballot sets returned for approval / `greedy` / non-experimental instances.

**Research questions.** (1) Under a fixed greedy approval allocation rule and sealed synthetic
ballot dropout, does an uncertainty-directed cell-query policy improve exact allocation match,
Jaccard overlap and query efficiency relative to uniform querying at a fixed budget? (2) Do small
preference groups and rare-project supporters experience different coverage gaps under the two
policies? (3) Are the complete-ballot allocations budget-checkable and are policy inputs sealed
from unqueried hidden ballots?

**Contributions.** First, we preserve and verify 20 raw Pabulib Toulouse 2022 ballot files with
source URLs and SHA-256 digests, covering 7,014 complete ballots and 199 projects. Second, we
define a deterministic greedy approval rule and check every complete-ballot allocation against its
district budget. Third, we implement a sealed evaluator that masks ballot cells under synthetic
dropout and compares uniform and uncertainty-directed cell queries with a bundle-aware posterior
over observed ballot patterns. Fourth, we report paired district-level effects, sensitivity across
dropout rates and query budgets, and evaluator-only group coverage checks while keeping empirical
and population-representation claims out of scope.

## Relation to prior work

Participatory-budgeting research has developed data formats, libraries and comparative analyses
around real municipal ballots [@pabulib; @faliszewski2023pabulib]. Our study uses those ballots
as a fixed data substrate and does not propose a new social-choice rule; the rule is fixed to
greedy approval voting so that differences between policies reflect information gathering rather
than rule choice. Missingness is synthetic Monte Carlo dropout independent of vote contents, not
observed abstention or non-participation.

The design follows simulation-study and preregistration practice: fixed rule, fixed masking
generator, paired districts, predefined interval definitions and reporting of null or interval-
spanning-zero results [@morris2019simulation; @nosek2018preregistration]. Data provenance and
software citation follow FAIR-data and software-citation guidance [@wilkinson2016fair;
@smith2016software]. The study is registered within the program's GNN and active-inference
ontology vocabulary [@gnnsoftware; @ontologyvfive; @fepsoftware], while all numerical claims are
bound to executable evidence.

## Design at a glance

The study design is summarized in [@fig:design].

| Element | Choice |
|---|---|
| Data | 20 Toulouse 2022 Pabulib districts; 7,014 complete ballots; 199 projects |
| Allocation rule | greedy approval: approval total descending, project id ascending; budget check |
| Missingness | synthetic ballot dropout independent of votes; rates 50%, 70%, 85% |
| Policies | uniform unrevealed cell vs uncertainty-targeted project cell |
| Primary setting | 70% dropout, 200 queries, 8 paired replicates per district (160 paired worlds) |
| Intervals | two-sided 95% t interval across 20 district-level paired differences |
| Group checks | evaluator-only small preference groups (≤2 voters) and rare-project supporters |

The remainder describes the data, allocation rule, estimator and sealed evaluator (Section 2),
reports primary, sensitivity and group results (Section 3), discusses validity boundaries and
next tests (Section 4), and records the reproduction protocol and claim register (Section 5).
