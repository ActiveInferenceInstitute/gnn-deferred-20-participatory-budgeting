"""Local exploratory pilot for GNN Research Study 20 (participatory budgeting).

The package keeps complete ballots behind an evaluator boundary. Policies see
only observed ballots, revealed cells, project costs and a fixed query budget.
"""

__all__ = [
    "allocation",
    "evaluator",
    "masking",
    "model",
    "pb_format",
    "policy",
    "study",
]
