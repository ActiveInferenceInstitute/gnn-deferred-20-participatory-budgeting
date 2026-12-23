# Methods

## Data and fixed allocation rule

The study uses all 20 Toulouse 2022 municipal participatory-budgeting ballot sets returned by
Pabulib for approval / `greedy` / non-experimental instances, with 8–30 projects and 80–1200
votes per district. The raw files are byte-preserved under `data/pabulib/` with URLs and SHA-256
digests in `data/source.json`; together they contain 7,014 complete recorded ballots and 199
projects (19 districts have 10 projects and district 9 has 9). Each ballot lists approved project
identifiers.

The allocation rule is fixed before simulation: greedy approval voting ranks projects by approval
total descending with `project_id` ascending as a deterministic tie-break, funds a project when
its cost fits the remaining budget, and otherwise continues scanning. Every complete-ballot
reference allocation is recomputed and checked against its budget in
`evidence/allocation-checks.json`.

## Sealed view and synthetic missingness

Policies receive only a `MaskedView` containing complete observed ballots, hidden flags, revealed
cells, public project costs and the query budget. Complete ballots and evaluator-only group labels
stay behind the runner. Synthetic missingness is Monte Carlo ballot dropout independent of vote
contents: the masking generator receives only the voter count, mask rate and seed. This is not a
model of observed election abstention or of nonparticipants.

At each query, a policy selects an unrevealed cell defined by a hidden voter and project. The
uniform policy samples uniformly among unrevealed cells; the uncertainty policy samples a random
unrevealed cell in the project whose posterior funded status has highest entropy, with ties broken
by a Bernoulli variance proxy and then smaller project identifier. Both policies use the same
query budget and masking draws.

## Posterior estimator and evaluator groups

The bundle-aware empirical Bayes estimator treats observed complete ballot patterns as a
predictive pool. Hidden voters are represented by observed patterns matching every revealed cell,
with a maximum-matching fallback when none exists, and Laplace `+1/+2` smoothing applied per
project. Posterior allocation draws sample complete compatible observed ballots to retain
within-ballot approval correlations, and the greedy rule is recomputed on each draw. Exact match
is the fraction of posterior allocations equal to the complete-ballot allocation; Jaccard overlap
measures allocation similarity; query yes rate records the share of queried cells answered yes.

Evaluator-only group labels are defined from complete ballots and never passed to policies: small
preference groups are exact approval-pattern groups with at most two voters; rare projects are the
lowest quartile of projects by complete approval count; rare-project supporters approve at least
one rare project. Coverage gaps are signed as complete-allocation coverage minus estimated-
allocation coverage, so positive values mean the estimated allocation covers a group less than the
complete-ballot reference. Query lift is the query share directed to a group divided by that
group's hidden-voter share, with one indicating proportional querying.

## Paired evaluation, sensitivity and receipts

The primary setting uses 70% ballot dropout, a 200-query budget and eight paired replicates per
district (160 paired worlds). Sensitivity settings vary dropout (50%, 85% at 200 queries) and
query budget (100 queries at 70% dropout). Intervals are two-sided 95% t intervals over the 20
district-level paired differences (degrees of freedom 19). All numerical statements trace to
`data/measurements.json`, regenerated deterministically from committed evidence. The manuscript is
built with the pinned Template rendering checkout; `sh run.sh paper` verifies committed evidence,
regenerates figures and measurements, renders PDF and self-contained HTML, validates outputs and
writes a portable offline edition and receipt.
