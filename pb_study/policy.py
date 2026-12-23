"""Elicitation policies. Both receive only the MaskedView and public project data."""

from __future__ import annotations

import random
from decimal import Decimal
from typing import Mapping

from .masking import MaskedView
from .model import BundleModel
from .pb_format import Project


def choose_uniform(view: MaskedView, rng: random.Random) -> tuple[int, int]:
    """Choose uniformly among all unrevealed (hidden voter, project) cells."""
    total = view.available_cell_count()
    if total <= 0:
        raise ValueError("No unrevealed cell remains")
    offset = rng.randrange(total)
    for index in view.hidden_indices:
        unknown = view.unrevealed_projects(index)
        if offset < len(unknown):
            return index, rng.choice(unknown)
        offset -= len(unknown)
    raise AssertionError("Unreachable cumulative-cell offset")


def choose_uncertainty(
    view: MaskedView,
    model: BundleModel,
    projects: Mapping[int, Project],
    budget: Decimal,
    rng: random.Random,
    draws: int = 32,
) -> tuple[int, int]:
    """Target the project with the most uncertain funded status.

    Primary score is posterior entropy of the project's funded indicator from
    bundle-pattern posterior draws. Ties break by the model's remaining
    Bernoulli variance proxy, then by smaller project id. Within the chosen
    project, an eligible hidden voter is selected uniformly.
    """
    available = view.available_by_project()
    candidates = [pid for pid in view.project_ids if available[pid]]
    if not candidates:
        raise ValueError("No unrevealed cell remains")
    probabilities = model.posterior_funded_probabilities(
        projects, budget, rng, draws=draws
    )

    def score(pid: int) -> tuple[float, float, int]:
        probability = probabilities[pid]
        entropy = round(probability * (1.0 - probability), 12)
        variance = round(model.remaining_variance_proxy(pid), 12)
        return entropy, variance, -pid

    chosen_project = max(candidates, key=score)
    return rng.choice(available[chosen_project]), chosen_project
