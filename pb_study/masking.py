"""Ballot masking and the policy-visible view.

The masking generator receives only the number of voters. It never reads vote
contents, so the missingness mechanism is independent of the hidden ballots.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable

from .pb_format import Instance


def mask_ballots(n_voters: int, mask_rate: float, seed: int) -> tuple[bool, ...]:
    if n_voters <= 0:
        raise ValueError("Need at least one voter")
    if not 0.0 < mask_rate < 1.0:
        raise ValueError("mask_rate must lie strictly between zero and one")
    rng = random.Random(seed)
    hidden = tuple(rng.random() < mask_rate for _ in range(n_voters))
    if not any(hidden):
        raise ValueError("No ballot was hidden; choose another seed or higher rate")
    if all(hidden):
        raise ValueError("Every ballot was hidden; choose another seed or lower rate")
    return hidden


@dataclass
class MaskedView:
    """What an elicitation policy is allowed to see and remember."""

    project_ids: tuple[int, ...]
    hidden: tuple[bool, ...]
    observed_ballots: dict[int, tuple[int, ...]]
    partial: dict[int, dict[int, int]] = field(default_factory=dict)
    queries: list[dict] = field(default_factory=list)

    @classmethod
    def from_instance(cls, instance: Instance, hidden: Iterable[bool]) -> "MaskedView":
        hidden_tuple = tuple(bool(value) for value in hidden)
        if len(hidden_tuple) != len(instance.voters):
            raise ValueError("Mask length differs from voter count")
        if not any(hidden_tuple) or all(hidden_tuple):
            raise ValueError("Mask must hide at least one and reveal at least one ballot")
        observed: dict[int, tuple[int, ...]] = {}
        partial: dict[int, dict[int, int]] = {}
        for index, (voter, is_hidden) in enumerate(zip(instance.voters, hidden_tuple)):
            if is_hidden:
                partial[index] = {}
            else:
                observed[index] = tuple(sorted(voter.approvals))
        return cls(
            project_ids=instance.project_ids,
            hidden=hidden_tuple,
            observed_ballots=observed,
            partial=partial,
        )

    @property
    def hidden_indices(self) -> tuple[int, ...]:
        return tuple(i for i, is_hidden in enumerate(self.hidden) if is_hidden)

    def unrevealed_projects(self, voter_index: int) -> tuple[int, ...]:
        if not self.hidden[voter_index]:
            raise ValueError("Only hidden voters have unrevealed cells")
        known = self.partial[voter_index]
        return tuple(pid for pid in self.project_ids if pid not in known)

    def available_by_project(self) -> dict[int, tuple[int, ...]]:
        available: dict[int, list[int]] = {pid: [] for pid in self.project_ids}
        for index in self.hidden_indices:
            for pid in self.unrevealed_projects(index):
                available[pid].append(index)
        return {pid: tuple(indices) for pid, indices in available.items()}

    def available_cell_count(self) -> int:
        return sum(len(self.unrevealed_projects(i)) for i in self.hidden_indices)

    def record_reply(self, voter_index: int, project_id: int, value: int) -> None:
        if not self.hidden[voter_index]:
            raise ValueError("Reply target is not a hidden ballot")
        if project_id not in self.project_ids:
            raise ValueError("Unknown project")
        if project_id in self.partial[voter_index]:
            raise ValueError("Cell was already revealed")
        if value not in (0, 1):
            raise ValueError("Reply must be binary")
        self.partial[voter_index][project_id] = value
        self.queries.append(
            {"voter_index": voter_index, "project_id": project_id, "value": value}
        )

    def public_trace(self) -> dict:
        """Serializable view containing no unqueried hidden-voter approvals."""
        return {
            "schema": "pb-elicitation-public-view/v1",
            "project_ids": list(self.project_ids),
            "voter_count": len(self.hidden),
            "hidden_indices": list(self.hidden_indices),
            "observed_ballots": [
                {"voter_index": index, "approvals": list(approvals)}
                for index, approvals in sorted(self.observed_ballots.items())
            ],
            "queries": list(self.queries),
        }
