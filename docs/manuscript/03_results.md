# Results

## Allocation and sealing gates

All 20 complete-ballot greedy allocations are budget-checkable, and every policy sees only a
masked view. Unit tests verify that policy choices before a query are invariant to replacing all
hidden ballots and that public traces contain no unqueried hidden approvals [@fig:checks]. The
20 districts contain 7,014 complete recorded ballots and 199 projects.

## Primary elicitation setting

In the primary setting (70% ballot dropout, 200 queries, eight paired replicates per district),
uncertainty-directed querying has higher point estimates for allocation agreement than uniform
querying [@fig:results]. Exact allocation match rises from `0.700` to `0.769` (difference
`+0.06875`, 95% interval `[-0.005916, +0.143416]`), and Jaccard overlap rises from `0.872` to
`0.898` (difference `+0.027`, interval `[-0.008, +0.061]`). Both intervals include zero across the
20 paired district differences. Query yes rate is higher under uncertainty targeting: `0.170`
versus `0.241`, difference `+0.07125` with interval `[+0.023, +0.119]`.

| Metric | Uniform | Uncertainty | Difference (U minus uniform) | 95% interval |
|---|---:|---:|---:|---|
| Exact allocation match | 0.700 | 0.769 | +0.06875 | [-0.005916, +0.143416] |
| Jaccard overlap | 0.872 | 0.898 | +0.02670 | [-0.007529, +0.060937] |
| Query yes rate | 0.170 | 0.241 | +0.07125 | [+0.023022, +0.119478] |
| Small-group coverage gap | -0.011 | -0.012 | -0.0014 | [-0.0111, +0.0083] |
| Rare-group coverage gap | -0.0269 | -0.0275 | -0.0007 | [-0.0223, +0.0210] |
| Small-group query lift | 0.990 | 0.988 | -0.0026 | [-0.0464, +0.0413] |
| Rare-group query lift | 0.990 | 0.996 | +0.0056 | [-0.0737, +0.0849] |

: Primary setting summary across 20 districts under 70% dropout and 200 queries. {#tbl:primary}

## Coverage and query-lift checks

Coverage gaps are signed as complete-allocation coverage minus estimated-allocation coverage.
Small-group and rare-group coverage-gap differences are near zero and all intervals span zero
[@fig:checks]. Small-group coverage is `-0.011` under uniform and `-0.012` under uncertainty;
rare-group coverage is `-0.0269` under uniform and `-0.0275` under uncertainty. Small-group query
lift is `0.990` versus `0.988` and rare-group query lift is `0.990` versus `0.996`; both are near
proportional querying, with intervals spanning zero. These checks do not show differential small-
group or rare-group underrepresentation in this pilot; negative coverage gaps mean the estimated
allocation covers these groups slightly more than the reference allocation, not less, and Laplace
smoothing may contribute to that direction.

## Sensitivity across dropout and query budget

The allocation-match point estimate favors uncertainty-directed elicitation at 200 queries across
the 50%, 70% and 85% dropout settings, but the 100-query sensitivity is near null [@fig:sensitivity].
At 50% dropout, exact match is `0.8125` under uniform versus `0.8625` under uncertainty
(difference `+0.05`, interval `[-0.022, +0.122]`). At 85% dropout, exact match is `0.65` versus
`0.70` (difference `+0.05`, interval `[-0.011, +0.111]`). At 70% dropout with 100 queries, exact
match is `0.7125` versus `0.70` (difference `-0.0125`, interval `[-0.059, +0.034]`).

## Evidence boundary

These results describe one city and year with synthetic ballot dropout independent of vote
contents, evaluator-defined groups, no demographics, no nonparticipant sampling frame and no real
query costs. They support a conditional statement about elicitation efficiency under a fixed rule
and masking generator; they do not establish causal effects of voting rules or population
representation.
