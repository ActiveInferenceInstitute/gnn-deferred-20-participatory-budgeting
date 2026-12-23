# Participatory budgeting elicitation pilot

Local exploratory evidence for GNN Research Study 20. No remote writes or public release occurred.

Data: 20 Toulouse 2022 Pabulib district ballot sets; 7014 recorded complete ballots; 199 projects.

Reference rule: greedy approval voting, approval total descending with `project_id` ascending tie-break, fund a project when its cost fits the remaining budget. Every reference allocation is checked against its budget in `allocation-checks.json`.

## Primary comparison (mask rate 0.70, 200 queries, 8 paired replicates per district)

| Metric | Uniform | Uncertainty-directed | Difference (I - U) | 95% t CI over 20 districts | Districts + / - / tie |
|---|---:|---:|---:|---|---|
| `exact_match` | 0.700000 | 0.768750 | +0.068750 | [-0.005916, +0.143416] | 8 / 3 / 9 |
| `jaccard` | 0.871560 | 0.898264 | +0.026704 | [-0.007529, +0.060937] | 8 / 3 / 9 |
| `all_voter_coverage_gap` | 0.001138 | -0.000219 | -0.001357 | [-0.007494, +0.004780] | 7 / 4 / 9 |
| `small_group_coverage_gap` | -0.010931 | -0.012348 | -0.001417 | [-0.011121, +0.008286] | 5 / 6 / 9 |
| `rare_group_coverage_gap` | -0.026871 | -0.027522 | -0.000651 | [-0.022256, +0.020954] | 5 / 4 / 11 |
| `small_query_share` | 0.160438 | 0.162375 | +0.001937 | [-0.004628, +0.008503] | 9 / 11 / 0 |
| `rare_query_share` | 0.067156 | 0.067344 | +0.000188 | [-0.004041, +0.004416] | 11 / 8 / 1 |
| `small_query_lift` | 0.990276 | 0.987690 | -0.002586 | [-0.046428, +0.041256] | 9 / 11 / 0 |
| `rare_query_lift` | 0.990038 | 0.995626 | +0.005588 | [-0.073713, +0.084890] | 12 / 8 / 0 |
| `query_yes_rate` | 0.169656 | 0.240906 | +0.071250 | [+0.023022, +0.119478] | 15 / 5 / 0 |

## Sensitivity settings

| Setting | Policy | Exact match | Jaccard | Small-group coverage gap | Rare-group coverage gap | Small query lift | Rare query lift |
|---|---|---:|---:|---:|---:|---:|---:|
| primary-mask0.70-budget200 | Uniform | 0.7000 | 0.8716 | -0.0109 | -0.0269 | 0.990 | 0.990 |
| primary-mask0.70-budget200 | Uncertainty-directed | 0.7688 | 0.8983 | -0.0123 | -0.0275 | 0.988 | 0.996 |
| sensitivity-mask0.50-budget200 | Uniform | 0.8125 | 0.9168 | -0.0141 | -0.0397 | 0.966 | 0.930 |
| sensitivity-mask0.50-budget200 | Uncertainty-directed | 0.8625 | 0.9387 | -0.0158 | -0.0270 | 0.997 | 0.987 |
| sensitivity-mask0.85-budget200 | Uniform | 0.6500 | 0.8488 | -0.0046 | -0.0434 | 0.977 | 0.953 |
| sensitivity-mask0.85-budget200 | Uncertainty-directed | 0.7000 | 0.8672 | +0.0026 | -0.0231 | 1.047 | 0.981 |
| sensitivity-mask0.70-budget100 | Uniform | 0.7125 | 0.8774 | -0.0160 | -0.0362 | 0.990 | 0.917 |
| sensitivity-mask0.70-budget100 | Uncertainty-directed | 0.7000 | 0.8764 | -0.0162 | -0.0382 | 0.969 | 1.000 |

## Interpretation boundary

The missingness generator is artificial Monte Carlo ballot dropout, independent of vote values. Group labels are evaluator-only and use complete ballots. Coverage gaps compare an estimated allocation with the complete-ballot allocation, not with a normative representation target. The pilot has one city and year, no voter demographics, no nonparticipant sampling frame and no real query costs. It does not establish a causal effect of voting rules or a population-representation claim.
