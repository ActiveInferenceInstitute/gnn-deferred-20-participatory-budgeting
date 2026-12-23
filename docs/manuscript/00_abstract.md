# Abstract

**Context.** Participatory budgeting lets residents allocate a public budget by approving project
bundles. When ballots are incomplete or only partially observed, a planner must decide which voter
cells to query and whether the resulting allocation still represents small or rare preference
groups. Real ballot records with a fixed allocation rule can be used to test elicitation policies
under controlled missingness, while keeping the limits of one city and synthetic dropout explicit.

**Approach.** We use all 20 Toulouse 2022 municipal participatory-budgeting ballot sets returned
by Pabulib for approval / `greedy` / non-experimental instances: 7,014 complete recorded ballots
and 199 projects across 20 districts. A fixed greedy approval rule ranks projects by approval
total descending with project identifier as tie-break and funds a project when its cost fits the
remaining budget. A sealed evaluator hides ballot cells under synthetic Monte Carlo dropout
independent of vote contents and compares two policies at a fixed query budget: `uniform`, which
queries a random unrevealed cell, and `uncertainty`, which targets the project whose posterior
funded status has highest entropy. The bundle-aware empirical Bayes estimator forms posterior
allocations from complete compatible observed ballot patterns with Laplace smoothing.

**Findings.** In the primary setting (70% ballot dropout, 200 queries, eight paired replicates per
district; 160 paired worlds), uncertainty-directed querying raises exact allocation match from
`0.700` to `0.769` (paired difference `+0.06875`, 95% interval `[-0.005916, +0.143416]`) and
Jaccard overlap from `0.872` to `0.898` (difference `+0.027`, interval `[-0.008, +0.061]`).
Query yes rate is higher under uncertainty targeting (`0.170` versus `0.241`; difference `+0.071`,
interval `[+0.023, +0.119]`). Small-group and rare-group coverage-gap differences are near zero
with intervals spanning zero, so the pilot finds no clear evidence of differential
underrepresentation under its evaluator-defined groups.

**Scope.** One city/year (Toulouse 2022), synthetic ballot dropout that is not observed election
abstention, evaluator-defined groups from complete ballots, and no voter demographics, nonparticipant
sampling frame or real query cost. Coverage gaps compare estimated allocations with the
complete-ballot reference allocation, not a normative representation target. The allocation-match
point estimate favors uncertainty targeting but the primary interval includes zero, and the
100-query sensitivity is near null (`-0.0125`).

**Outlook.** The pilot provides a sealed, rule-checkable elicitation testbed for broader ballot
sets and alternative group definitions, without turning synthetic missingness into a claim about
real election representation.

**Keywords:** participatory budgeting; preference elicitation; uncertainty sampling; Pabulib;
group coverage; paired districts; reproducibility
