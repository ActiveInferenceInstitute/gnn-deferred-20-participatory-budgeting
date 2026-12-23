# Protocol, review and promotion-gate disposition

## Decision and information boundary

This pilot asks whether directing a fixed number of cell-level ballot queries
toward allocation-uncertain projects improves agreement with the complete-ballot
greedy allocation compared with uniform cell queries, and whether either
elicitation policy underrepresents small preference groups. It is an
exploratory local comparison for GNN Research Study 20, not a preregistered
confirmatory trial.

Before any query, a policy sees only non-hidden complete ballots, hidden-voter
indices, project metadata and the query budget. The runner holds complete
ballots and returns only the requested cell value. The evaluator reads complete
ballots and group labels after the run. Masking depends only on voter count,
mask rate and seed; it never reads ballot values. Tests check first-action
invariance after replacing every hidden ballot, trace structure, duplicate
replies, source counts and sealed allocation receipts.

## Fixed choices

- **Instances:** all 20 Toulouse 2022 Pabulib approval / `greedy` /
  non-experimental district files returned by the selection query in
  `data/source.json`, sorted by district number 1..20. No selection by observed
  outcome.
- **Complete-ballot rule:** greedy approval voting with total approvals
  descending and project id ascending tie-break. This was fixed before
  evaluating any pilot comparison; all 20 reference receipts are independently
  recomputed from parsed ballots.
- **Primary grid:** mask rate 0.70, query budget 200, 8 paired replicates per
  district. One shared mask and one shared policy seed per pair; replicate
  indices are simulation draws, not independent districts. The district is the
  independent unit (n = 20) and each district's replicates are averaged before
  the paired t interval.
- **Sensitivity grid:** mask 0.50 at 200 queries, mask 0.85 at 200 queries and
  mask 0.70 at 100 queries, four replicates per district each. These were
  chosen to separate dropout intensity from query-budget effects.
- **Posterior draws:** 32 per uncertainty query; deterministic given policy seed.
- **Small preference groups:** exact approval-pattern groups with at most two
  voters (predeclared evaluator definition). Aggregate size ranged from 15 to
  62 voters across districts.
- **Rare groups:** lowest quartile of projects by complete approval count
  (two projects in every district), and voters approving at least one of them.
- **Metrics:** exact set match and Jaccard overlap with the complete-ballot
  allocation; signed coverage gaps for all voters, small groups and rare groups;
  query share/lift for each group and query yes rate.

## Findings

1. **Allocation agreement.** Under the primary setting, exact match was 0.7000
   for uniform and 0.7688 for uncertainty-directed, difference +0.0688
   (95% t interval −0.0059 to +0.1434). Jaccard difference was +0.0267
   (−0.0075 to +0.0609). The same positive point direction appeared at 50%
   and 85% dropout with 200 queries (+0.0500 exact match in both), while the
   100-query sensitivity was null (−0.0125, interval −0.0586 to +0.0336).
   This is suggestive but inconclusive evidence at 200 queries and no
   evidence that 100 queries is enough to separate the policies.
2. **Query answers.** Uncertainty-directed queries returned yes more often
   (+0.0713; 95% interval +0.0230 to +0.1195; 15 of 20 districts positive).
   That is consistent with spending queries on projects near the funding
   decision rather than uniformly over rare and low-support projects. It is a
   descriptive query-efficiency difference, not proof of lower real query cost.
3. **Representation.** Small-group coverage-gap difference was −0.0014
   (−0.0111 to +0.0083) and rare-group coverage-gap difference −0.0007
   (−0.0223 to +0.0210). Query lifts were 0.988 and 0.996 on average, with
   intervals spanning one. There is no clear evidence that uncertainty-directed
   elicitation underrepresents these groups. Query lifts are near one because
   uniform-cell allocation of a fixed query budget naturally tracks hidden-group
   share and the uncertainty policy selects voters uniformly within a chosen
   project.
4. **Signed gaps require care.** Gap is complete-allocation coverage minus
   estimated-allocation coverage. Negative means the estimated allocation
   slightly over-covers the group relative to the reference; positive means
   under-coverage. The negative small/rare gaps are small and may partly reflect
   Laplace +1/+2 smoothing lifting low-support project totals. They are not a
   fairness success criterion.

## Promotion gate

The GNN research program entry's gate asks to proceed once the complete-ballot rule returns
a checkable allocation and masking preserves a sealed evaluator. Locally:

- **Satisfied:** all 20 complete-ballot allocations return budget-checkable
  receipts (`evidence/allocation-checks.json`); masking and public traces
  exclude hidden ballot contents; the sealed-boundary and tamper tests pass;
  evidence replays byte-for-byte under `sh run.sh verify`.
- **Not satisfied / Remains out of scope:** generalizing to real partial ballots or
  low-turnout elections with observed missingness mechanisms; a sampling frame
  for nonparticipants; policy effects under alternative rules (for example
  equal shares, knapsack or threshold greedy); and external review. No
  population-representation, legal, causal or citywide claim follows.

## Limitations and next test

- Artificial ballot dropout is independent of vote contents and does not model
  who abstains or why. Real Pabulib files contain partial ballots; a next layer
  should pin a versioned partial-ballot subset and model its observed
  missingness separately from this artificial generator.
- Only one city and year (Toulouse 2022), approval votes and one greedy rule.
  Other Pabulib cities/years and other voting rules may reverse the tradeoff.
- The bundle model assumes hidden ballots are exchangeable with observed
  ballots within a district and conditions only on revealed cells. It ignores
  demographics, geography and campaign information.
- Group definitions are evaluator-only and deliberately simple. Equal-share or
  proportional representation objectives should be evaluated explicitly rather
  than inferred from greedy coverage.
- Query cost is a fixed cell count. A real elicitation process has incomplete
  responses, refusal, survey-mode effects and possibly adaptive stopping.

## Reproducibility record

- Python 3.13.18, standard library only.
- 36 unit tests pass in under one second (`sh run.sh check`); test names are
  in `verification/test-index.csv` and `verification/check.log`.
- Full study evidence and deterministic replay both completed; replay compared
  all seven evidence files byte-for-byte (`verification/replay.log`: `ok: true`,
  `evidence_files_checked: 7`, `replayed_files: 7`).
- Standard receipt: `verification.json`; package checksums: `SHA256SUMS`
  (51 files, 0 failures).
- No remote, public, merged or archival action was taken. `outputs/Program/Research.json`
  remains unchanged.
