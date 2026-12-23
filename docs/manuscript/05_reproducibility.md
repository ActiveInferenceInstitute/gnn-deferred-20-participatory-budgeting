# Reproducibility

## Environment and commands

Use Python 3.14 or 3.15 from the repository root and run checks under both interpreters:

```sh
PYTHON=python3.15 sh run.sh check
PYTHON=python3.14 sh run.sh check
PYTHON=python3.15 sh run.sh verify
PYTHON=python3.15 sh run.sh evidence
```

`sh run.sh check` runs the 36 pilot unit tests and publication metadata checks. `sh run.sh verify`
checks the evidence manifest and replays the full evidence grid in a temporary directory, requiring
byte-for-byte equality; on the original host this takes several minutes because posterior draws
dominate runtime. `sh run.sh evidence` performs fast committed-evidence and data-source manifest
hash verification without rewriting evidence. `sh run.sh paper` builds the manuscript with
`TEMPLATE_ROOT` pointing at the pinned Template checkout whose Git tree is
`30248e8722ff73227b3c090829a57e913ef517f6`; the wrapper verifies the renderer tree, checks
evidence, regenerates `data/measurements.json` and figures, renders PDF and HTML, validates
outputs and writes the offline edition and receipt.

## Evidence file map

| File | Role | Scope |
|---|---|---|
| `data/source.json` | Pabulib provenance with URLs, retrieval metadata, parsed district metadata and SHA-256 digests | 20 raw Toulouse 2022 `.pb` files |
| `evidence/protocol.json` | Fixed data, allocation rule, estimator, evaluator group and grid definitions | Fixed study protocol |
| `evidence/allocation-checks.json` | Complete-ballot greedy allocations and budget checks | All 20 districts |
| `evidence/world-results.json` | All policy-world rows | 800 rows across settings and policies |
| `evidence/analysis.json` | District-level paired summaries, intervals and primary/sensitivity summaries | All reported results |
| `evidence/district-summary.csv` | District-level summary table | 20 districts |
| `evidence/sample-traces.json` | Two public traces for district 20 with no unqueried hidden ballots | Sealing demonstration |
| `evidence/report.md` | Human-readable generated tables and interpretation boundary | Supporting summary |
| `evidence/manifest.json` | SHA-256 digests of evidence and study code files | Committed evidence identity |

: Evidence map from reported claims to local records and scope. {#tbl:evidence-map}

The historical local pilot receipt is `verification.json` (schema
`gnn-research-study-verification/v1`), with logs and test inventory under `verification/`. The
paper receipt is `paper/receipt.json`; it records page count, figure count, offline HTML digest,
PDF digest, source revision, release status and evidence manifest digest. The tracked manuscript
artifacts are `paper/gnn-domain-participatory-budgeting.pdf` and `.html`.

## Claims, attribution and boundaries

Every numerical statement in the manuscript traces to `data/measurements.json`, generated
deterministically by `scripts/register.py` from committed evidence files; the Template evidence
registry validates strict numeric claims and figure references against these records.
`docs/claims.md` summarizes the claim-to-evidence map. Raw Pabulib files were retrieved from
`pabulib.org` on 2026-12-22 and are byte-preserved with attribution to Faliszewski et al. and
Stolicki et al. [@pabulib; @faliszewski2023pabulib]. Software and data provenance follow citation
and FAIR-data practice [@smith2016software; @wilkinson2016fair].

This is a public research preprint: the version DOI is
[10.5281/zenodo.25581002](https://doi.org/10.5281/zenodo.25581002), the concept DOI is
[10.5281/zenodo.25581001](https://doi.org/10.5281/zenodo.25581001), the source release is
[v2026.12.23](https://github.com/ActiveInferenceInstitute/gnn-domain-participatory-budgeting/releases/tag/v2026.12.23),
and no peer review is implied. The historical pilot receipt records the pilot state before publication
preparation; the current receipt is regenerated from the same committed evidence and code during
the manuscript build. All findings remain bounded by the synthetic dropout, fixed rule, evaluator-
defined groups and single city/year described in `docs/review.md`.
