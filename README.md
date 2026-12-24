# Participatory budgeting: whose priorities remain uncertain after the vote?

[Read the paper](paper/gnn-domain-participatory-budgeting.pdf) · [Manuscript source](docs/manuscript/) · [Reproduce the work](docs/release.md) · [Evidence](evidence/) · [Source release v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-participatory-budgeting/tree/v2026.12.23)

Daniel Ari Friedman · Active Inference Institute · [daniel@activeinference.institute](mailto:daniel@activeinference.institute)

**Preprint** · [DOI 10.5281/zenodo.25581002](https://doi.org/10.5281/zenodo.25581002) · [Concept DOI 10.5281/zenodo.25581001](https://doi.org/10.5281/zenodo.25581001) · [Zenodo record 25581002](https://zenodo.org/records/25581002) · [alphaXiv AI Track discussion](https://www.alphaxiv.org/abs/2612.participatory-budgeting-voter-priorities) · [Source release v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-participatory-budgeting/releases/tag/v2026.12.23) · [Offline HTML](paper/gnn-domain-participatory-budgeting.html) · [Source on main](https://github.com/ActiveInferenceInstitute/gnn-domain-participatory-budgeting/tree/main)

**Status: published research preprint; DOI [10.5281/zenodo.25581002](https://doi.org/10.5281/zenodo.25581002) · Source release [v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-participatory-budgeting/tree/v2026.12.23).** Publication-ready manuscript for GNN Research Study 20 of the Active Inference Institute GNN program, with the verified pilot code, raw Pabulib
data, evidence, tests, local receipt, six-chapter manuscript and tracked PDF, HTML and offline receipt.

## Question

Whose priorities remain uncertain after the vote? We use all 20 Toulouse 2022 municipal
participatory-budgeting ballot sets returned by Pabulib for approval / `greedy` / non-experimental
instances: `7,014` complete recorded ballots and `199` projects. The fixed rule is greedy approval
voting (approval total descending, `project_id` ascending tie-break, fund a project when its cost
fits remaining budget). A sealed evaluator applies synthetic ballot dropout and compares `uniform`
and `uncertainty` cell queries at fixed budgets using a bundle-aware empirical Bayes estimator.

## Findings

- Primary setting (70% ballot dropout, 200 queries, 8 paired replicates across 20 districts):
  uncertainty-directed querying raises exact allocation match from `0.700` to `0.769` (difference
  `+0.06875`, 95% interval `[-0.005916, +0.143416]`) and query yes rate from `0.170` to `0.241`
  (difference `+0.07125`, interval `[+0.023022, +0.119478]`).
- Small-group and rare-group coverage gaps remain small with intervals spanning zero; this pilot
  finds no clear evidence of differential underrepresentation under its evaluator-defined groups.
- The allocation-match point estimate favors uncertainty targeting but includes zero, and the
  100-query sensitivity is near null (`-0.0125` exact match).

## Reproduce

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh verify
PYTHON=python3.15 sh run.sh paper   # requires TEMPLATE_ROOT pinned Template checkout
```

`sh run.sh check` runs the 36 pilot tests plus publication checks. `sh run.sh verify` replays the
full evidence grid in a temporary directory (about seven minutes on the original host) and requires
byte-for-byte equality. `sh run.sh evidence` verifies committed evidence and data-source manifest
hashes quickly without rewriting evidence. Tracked artifacts are `paper/gnn-domain-participatory-budgeting.pdf`,
`paper/gnn-domain-participatory-budgeting.html` and `paper/receipt.json`.

## Scope and boundary

One city/year (Toulouse 2022), synthetic Monte Carlo ballot dropout independent of vote contents,
evaluator-defined groups, no voter demographics, no nonparticipant sampling frame and no real query
costs. Coverage gaps compare estimated allocations with the complete-ballot reference allocation,
not a normative representation target. No causal voting-rule or population-representation claim is
made. Raw files are byte-preserved with URLs and SHA-256 digests in `data/source.json`; see
`docs/review.md` and `docs/claims.md`.
