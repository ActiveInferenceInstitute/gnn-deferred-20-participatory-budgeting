# Evidence and claim provenance

| Claim | Source or executable measurement | Scope |
|---|---|---|
| Uncertainty-directed queries raise exact allocation match point estimate versus uniform at 200 queries under 70% dropout (+0.06875, 95% interval spanning zero). | `evidence/analysis.json` (`settings["primary-mask0.70-budget200"].summary.exact_match`); `evidence/report.md`; `tests/test_study.py`. | 20 Toulouse districts, 8 paired replicates each (160 paired worlds); synthetic ballot dropout. |
| Query yes rate is higher under uncertainty targeting (+0.07125, interval above zero). | `evidence/analysis.json` (`summary.query_yes_rate`); `evidence/report.md`. | Descriptive query efficiency measure; not a normative target. |
| Small-group and rare-group coverage gaps are near zero with intervals spanning zero. | `evidence/analysis.json` (`summary.small_group_coverage_gap`, `summary.rare_group_coverage_gap`); `tests/test_model.py`. | Evaluator-defined groups from complete ballots; no demographics or population sampling frame. |
| Complete-ballot greedy allocations are budget-checkable for all 20 districts and policies see only masked views. | `evidence/allocation-checks.json`, `evidence/protocol.json`; `tests/test_allocation.py`, `tests/test_sealing.py`. | Fixed rule and interface controls; no causal rule effect or field representation claim. |

All headline numbers retain the city/year, dropout rate, query budget, paired replicates and
interval definition in the manuscript. No population-representation, causal or deployment claim is
made.
