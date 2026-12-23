# Discussion

## What the evidence supports

In all 20 Toulouse 2022 Pabulib district ballot sets, complete-ballot greedy approval allocations
are budget-checkable and the sealed evaluator prevents unqueried hidden ballots from entering
policy inputs. Under 70% synthetic ballot dropout and a 200-query budget, uncertainty-directed
querying improves point estimates for exact allocation match and Jaccard overlap relative to
uniform querying, and significantly raises the query yes rate. However, the allocation-match
interval includes zero across the 20 district differences, and the 100-query sensitivity is
essentially null. The honest summary is therefore conditional: targeted querying is efficient in
query yes rate and has favorable point estimates, but this pilot does not establish a reliable
allocation-match benefit under every masking and budget condition.

The coverage checks are similarly bounded. Small-group and rare-group coverage-gap differences
are near zero with intervals spanning zero, and query lifts are near one. This pilot finds no
clear evidence of differential small-group or rare-group underrepresentation under its
evaluator-defined groups. Coverage gaps compare an estimated allocation with the complete-ballot
reference allocation under the same fixed rule; they are not a normative representation target
and do not include nonparticipants.

## Relation to prior work and program context

Pabulib provides a shared library of real participatory-budgeting ballot sets and tools for
data-driven analysis [@pabulib; @faliszewski2023pabulib]. We use its Toulouse 2022 districts as a
fixed substrate and keep the allocation rule and missingness generator transparent so that
elicitation effects are not confused with rule choice or observed turnout. The study adds a
sealed-view control and paired district analysis to the program's GNN Research Study series.

The design follows simulation-study and preregistration discipline: fixed rule, predefined
estimands, paired districts and all sensitivity conditions retained [@morris2019simulation;
@nosek2018preregistration]. Data and software provenance follow FAIR and software-citation
practice [@wilkinson2016fair; @smith2016software], and the study is registered in the program's
GNN and active-inference ontology vocabulary [@gnnsoftware; @ontologyvfive; @fepsoftware].
All numerical claims are registry-bound to committed evidence rather than hand-entered into the
manuscript.

## Threats to validity and limitations

- **Single city and year.** All 20 districts are from Toulouse 2022; ballot structures, project
  costs and participation patterns may differ elsewhere.
- **Synthetic missingness.** Ballot dropout is independent Monte Carlo masking, not observed
  abstention, spoiled ballots or non-participation. It cannot identify real turnout or
  representation effects.
- **Evaluator-defined groups.** Small preference groups and rare-project supporters are defined
  from complete ballots and evaluator-only; they are not demographic groups and have no
  population sampling frame.
- **Allocation rule scope.** The greedy approval rule is fixed and simple; results may differ
  under proportional, Knapsack or other rules, and this study makes no causal claim about rule
  effects.
- **Query-cost abstraction.** Queries cost one cell from a fixed budget; real elicitation has
  heterogeneous respondent burden, fatigue and nonresponse.
- **Estimator assumptions.** The bundle-aware empirical Bayes posterior uses observed complete
  ballot patterns and Laplace smoothing; smoothing can affect coverage-gap sign and posterior
  allocation concentration.

## Implications and next tests

For participatory-budgeting tooling, the pilot suggests that uncertainty-targeted questions can
increase informative yes/no answers and may improve allocation agreement, but claims should be
conditioned on dropout and query budget. Tools should expose both allocation agreement and group-
coverage diagnostics, and should label synthetic missingness clearly rather than presenting it as
observed abstention.

Next tests should (1) replicate across cities and years with permitted Pabulib instances; (2)
compare elicitation policies under alternative allocation rules with rule choice held fixed; (3)
introduce respondent-burden models and nonresponse separately from value uncertainty; (4)
define group coverage with transparent normative criteria and community input; and (5) evaluate
whether adaptive querying changes representation when nonparticipants have a documented sampling
frame.

## Conclusion

A sealed ballot-elicitation pilot on all 20 Toulouse 2022 Pabulib districts shows that
uncertainty-directed queries raise query yes rate and yield favorable but interval-spanning point
estimates for allocation agreement at 200 queries, with near-zero coverage-gap differences and
no clear evidence of differential small-group or rare-group underrepresentation. The result is a
bounded, reproducible testbed for elicitation and group-coverage diagnostics, not a population-
representation or causal voting-rule claim.
