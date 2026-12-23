"""Bundle-aware predictive model for partially observed approval ballots."""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from decimal import Decimal
from typing import Iterable, Mapping

from .allocation import greedy_allocation
from .pb_format import Project
from .masking import MaskedView


class BundleModel:
    """Empirical-Bayes model over observed complete ballot patterns.

    For each hidden voter, compatible observed ballots are those matching every
    revealed cell. A hidden project's prediction uses Laplace smoothing over
    compatible ballots. Posterior allocation draws sample a complete compatible
    pattern for each hidden voter, retaining within-ballot correlations.
    """

    def __init__(self, view: MaskedView):
        self.project_ids = view.project_ids
        self.observed_counts: Counter[frozenset[int]] = Counter(
            frozenset(approvals) for approvals in view.observed_ballots.values()
        )
        self.observed_total = sum(self.observed_counts.values())
        if self.observed_total <= 0:
            raise ValueError("At least one observed ballot is required")
        self._patterns = tuple(
            (pattern, count)
            for pattern, count in sorted(
                self.observed_counts.items(), key=lambda item: tuple(sorted(item[0]))
            )
        )
        self._project_observed = {
            pid: sum(
                count for pattern, count in self._patterns if pid in pattern
            )
            for pid in self.project_ids
        }
        self._compatible_cache: dict[tuple[tuple[int, int], ...], tuple[tuple[frozenset[int], int], ...]] = {}
        self.partial: dict[int, dict[int, int]] = {
            index: dict(view.partial.get(index, {})) for index in view.hidden_indices
        }

    def observe(self, voter_index: int, project_id: int, value: int) -> None:
        if voter_index not in self.partial:
            raise ValueError("Unknown hidden voter")
        if project_id not in self.project_ids:
            raise ValueError("Unknown project")
        if project_id in self.partial[voter_index]:
            raise ValueError("Cell was already revealed")
        if value not in (0, 1):
            raise ValueError("Reply must be binary")
        self.partial[voter_index][project_id] = value

    @staticmethod
    def _signature(partial: Mapping[int, int]) -> tuple[tuple[int, int], ...]:
        return tuple(sorted(partial.items()))

    def _compatible(self, signature: tuple[tuple[int, int], ...]) -> tuple[tuple[frozenset[int], int], ...]:
        cached = self._compatible_cache.get(signature)
        if cached is not None:
            return cached
        if not signature:
            result = self._patterns
        else:
            exact = [
                (pattern, count)
                for pattern, count in self._patterns
                if all((pid in pattern) == bool(value) for pid, value in signature)
            ]
            if exact:
                result = tuple(exact)
            else:
                # No observed ballot matches every revealed bit. Retain the
                # ballots matching the largest number of revealed bits.
                matches = []
                for pattern, count in self._patterns:
                    score = sum((pid in pattern) == bool(value) for pid, value in signature)
                    matches.append((score, pattern, count))
                best = max(score for score, _, _ in matches)
                result = tuple(
                    (pattern, count)
                    for score, pattern, count in matches
                    if score == best and score > 0
                )
                if not result:
                    result = self._patterns
        self._compatible_cache[signature] = result
        return result

    def conditional_probability(self, voter_index: int, project_id: int) -> float:
        if voter_index not in self.partial:
            raise ValueError("Voter is not hidden")
        if project_id not in self.project_ids:
            raise ValueError("Unknown project")
        compatible = self._compatible(self._signature(self.partial[voter_index]))
        total = sum(count for _, count in compatible)
        yes = sum(count for pattern, count in compatible if project_id in pattern)
        return (yes + 1.0) / (total + 2.0)

    def estimate_totals(self) -> dict[int, float]:
        totals = {pid: float(self._project_observed[pid]) for pid in self.project_ids}
        groups: dict[tuple[tuple[int, int], ...], int] = Counter(
            self._signature(partial) for partial in self.partial.values()
        )
        for signature, multiplicity in groups.items():
            compatible = self._compatible(signature)
            total = sum(count for _, count in compatible)
            for pid in self.project_ids:
                yes = sum(count for pattern, count in compatible if pid in pattern)
                probability = (yes + 1.0) / (total + 2.0)
                totals[pid] += multiplicity * probability
        return totals

    def posterior_funded_probabilities(
        self,
        projects: Mapping[int, Project],
        budget: Decimal,
        rng: random.Random,
        draws: int = 32,
    ) -> dict[int, float]:
        if draws <= 0:
            raise ValueError("Need positive posterior draws")
        groups: dict[tuple[tuple[int, int], ...], list[int]] = defaultdict(list)
        for index, partial in self.partial.items():
            groups[self._signature(partial)].append(index)
        prepared: dict[tuple[tuple[int, int], ...], tuple[list[frozenset[int]], list[int], int]] = {}
        for signature, indices in groups.items():
            compatible = self._compatible(signature)
            patterns = [pattern for pattern, _ in compatible]
            weights = [count for _, count in compatible]
            prepared[signature] = (patterns, weights, len(indices))
        base = {pid: float(self._project_observed[pid]) for pid in self.project_ids}
        funded = {pid: 0 for pid in self.project_ids}
        for _ in range(draws):
            totals = dict(base)
            for signature, (patterns, weights, group_size) in prepared.items():
                for pattern in rng.choices(patterns, weights=weights, k=group_size):
                    for pid in pattern:
                        totals[pid] += 1
            for pid in greedy_allocation(totals, projects, budget):
                funded[pid] += 1
        return {pid: funded[pid] / draws for pid in self.project_ids}

    def remaining_variance_proxy(self, project_id: int) -> float:
        """Expected Bernoulli variance of unrevealed cells for one project."""
        answer = 0.0
        for index, partial in self.partial.items():
            if project_id in partial:
                continue
            probability = self.conditional_probability(index, project_id)
            answer += probability * (1.0 - probability)
        return answer
