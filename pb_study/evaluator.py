"""Sealed evaluator: reads complete ballots only after a policy has finished."""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass

from .allocation import greedy_allocation
from .masking import MaskedView
from .pb_format import Instance


@dataclass(frozen=True)
class Truth:
    counts: dict[int, int]
    allocation: tuple[int, ...]
    small_group_indices: frozenset[int]
    rare_project_ids: frozenset[int]
    rare_group_indices: frozenset[int]


def build_truth(instance: Instance) -> Truth:
    """Construct complete-ballot reference and evaluator-only group labels.

    Small preference groups are exact approval-pattern groups with at most two
    voters. Rare projects are the lowest quartile of projects by complete
    approval count, with project id as a deterministic tie-break.
    """
    counts = dict(instance.computed_counts)
    allocation = greedy_allocation(counts, instance.projects, instance.budget)
    patterns = Counter(voter.approvals for voter in instance.voters)
    small_groups = frozenset(
        index
        for index, voter in enumerate(instance.voters)
        if patterns[voter.approvals] <= 2
    )
    rare_count = max(1, len(instance.projects) // 4)
    rare = frozenset(
        pid
        for pid, _ in sorted(instance.projects.items(), key=lambda item: (counts[item[0]], item[0]))[:rare_count]
    )
    rare_group = frozenset(
        index
        for index, voter in enumerate(instance.voters)
        if voter.approvals & rare
    )
    return Truth(
        counts=counts,
        allocation=allocation,
        small_group_indices=small_groups,
        rare_project_ids=rare,
        rare_group_indices=rare_group,
    )


def ballot_coverage(instance: Instance, indices: frozenset[int], selected: tuple[int, ...]) -> float:
    chosen = set(selected)
    values = []
    for index in sorted(indices):
        approvals = instance.voters[index].approvals
        if not approvals:
            raise ValueError("Empty ballot has no coverage denominator")
        values.append(len(approvals & chosen) / len(approvals))
    return statistics.fmean(values) if values else 0.0


def evaluate_world(
    instance: Instance,
    truth: Truth,
    estimated: tuple[int, ...],
    view: MaskedView,
) -> dict:
    """Score estimated allocation and elicitation trace against the full ballots."""
    reference = set(truth.allocation)
    estimated_set = set(estimated)
    union = reference | estimated_set
    exact = reference == estimated_set
    jaccard = len(reference & estimated_set) / len(union) if union else 1.0

    all_indices = frozenset(range(len(instance.voters)))
    full_all = ballot_coverage(instance, all_indices, tuple(reference))
    est_all = ballot_coverage(instance, all_indices, estimated)
    full_small = ballot_coverage(instance, truth.small_group_indices, tuple(reference))
    est_small = ballot_coverage(instance, truth.small_group_indices, estimated)
    full_rare = ballot_coverage(instance, truth.rare_group_indices, tuple(reference))
    est_rare = ballot_coverage(instance, truth.rare_group_indices, estimated)

    hidden_indices = view.hidden_indices
    hidden_count = len(hidden_indices)
    query_count = len(view.queries)
    if query_count <= 0:
        small_query_share = rare_query_share = yes_rate = 0.0
    else:
        small_query_share = sum(
            q["voter_index"] in truth.small_group_indices for q in view.queries
        ) / query_count
        rare_query_share = sum(
            q["voter_index"] in truth.rare_group_indices for q in view.queries
        ) / query_count
        yes_rate = sum(q["value"] for q in view.queries) / query_count
    small_hidden_share = (
        sum(index in truth.small_group_indices for index in hidden_indices) / hidden_count
    )
    rare_hidden_share = (
        sum(index in truth.rare_group_indices for index in hidden_indices) / hidden_count
    )
    return {
        "exact_match": int(exact),
        "jaccard": jaccard,
        "all_voter_coverage_gap": full_all - est_all,
        "small_group_coverage_gap": full_small - est_small,
        "rare_group_coverage_gap": full_rare - est_rare,
        "full_small_group_coverage": full_small,
        "estimated_small_group_coverage": est_small,
        "full_rare_group_coverage": full_rare,
        "estimated_rare_group_coverage": est_rare,
        "small_query_share": small_query_share,
        "small_hidden_share": small_hidden_share,
        "small_query_lift": small_query_share / small_hidden_share if small_hidden_share else None,
        "rare_query_share": rare_query_share,
        "rare_hidden_share": rare_hidden_share,
        "rare_query_lift": rare_query_share / rare_hidden_share if rare_hidden_share else None,
        "query_yes_rate": yes_rate,
        "queries_used": query_count,
        "queries_budget": None,  # filled by the runner
    }
