"""Fixed greedy approval-voting allocation rule with a checkable receipt."""

from __future__ import annotations

from decimal import Decimal
from typing import Mapping

from .pb_format import Project


def greedy_allocation(
    totals: Mapping[int, float | int | Decimal],
    projects: Mapping[int, Project],
    budget: Decimal,
) -> tuple[int, ...]:
    """Rank by estimated approvals (descending), project id (ascending).

    Fund each project that fits the remaining budget. A project that does not
    fit is skipped; later, cheaper projects remain eligible. Totals are rounded
    to 12 decimals only for tie comparison so floating image means have a
    stable order.
    """
    for pid in projects:
        if pid not in totals:
            raise ValueError(f"Missing approval total for project {pid}")
    order = sorted(projects, key=lambda pid: (-round(float(totals[pid]), 12), pid))
    remaining = budget
    selected: list[int] = []
    for pid in order:
        cost = projects[pid].cost
        if cost <= remaining:
            selected.append(pid)
            remaining -= cost
    return tuple(sorted(selected))


def allocation_receipt(
    totals: Mapping[int, float | int | Decimal],
    projects: Mapping[int, Project],
    budget: Decimal,
    selected: tuple[int, ...] | None = None,
) -> dict:
    chosen = greedy_allocation(totals, projects, budget) if selected is None else tuple(sorted(selected))
    if len(chosen) != len(set(chosen)):
        raise ValueError("Duplicate selected project")
    if set(chosen) - set(projects):
        raise ValueError("Unknown selected project")
    spent = sum((projects[pid].cost for pid in chosen), Decimal(0))
    remaining = budget - spent
    return {
        "selected": list(chosen),
        "spent": float(spent),
        "remaining": float(remaining),
        "within_budget": spent <= budget,
        "fits": [
            {
                "project_id": pid,
                "cost": float(projects[pid].cost),
                "estimated_approvals": round(float(totals[pid]), 9),
            }
            for pid in chosen
        ],
        "rule": {
            "name": "greedy-approval",
            "ranking": "estimated approvals descending; project_id ascending tie-break",
            "funding": "fund if cost <= remaining budget; skip otherwise",
            "budget": float(budget),
        },
    }


def verify_receipt(receipt: dict, projects: Mapping[int, Project], budget: Decimal) -> bool:
    selected = tuple(int(pid) for pid in receipt["selected"])
    if selected != tuple(sorted(selected)) or len(selected) != len(set(selected)):
        return False
    if set(selected) - set(projects):
        return False
    spent = sum((projects[pid].cost for pid in selected), Decimal(0))
    return spent <= budget and abs(float(spent) - receipt["spent"]) < 1e-9
