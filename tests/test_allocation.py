import unittest
from decimal import Decimal
from pathlib import Path

from pb_study.allocation import allocation_receipt, greedy_allocation, verify_receipt
from pb_study.evaluator import build_truth
from pb_study.pb_format import Project, load_corpus

DATA = Path(__file__).resolve().parents[1] / "data" / "pabulib"


def projects(costs):
    return {
        pid: Project(pid, Decimal(str(cost)), 0, f"p{pid}")
        for pid, cost in costs.items()
    }


class AllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.instances = load_corpus(DATA)

    def test_tie_break_uses_smaller_project_id(self):
        p = projects({9: 10, 2: 10, 5: 10})
        budget = Decimal("20")
        self.assertEqual(greedy_allocation({9: 5, 2: 5, 5: 5}, p, budget), (2, 5))

    def test_skip_over_budget_and_keep_scanning(self):
        p = projects({1: 80, 2: 30, 3: 20})
        self.assertEqual(
            greedy_allocation({1: 10, 2: 9, 3: 8}, p, Decimal("100")), (1, 3)
        )

    def test_exact_budget_fits(self):
        p = projects({1: 60, 2: 40})
        self.assertEqual(greedy_allocation({1: 2, 2: 1}, p, Decimal("100")), (1, 2))
        # Both permutations spend exactly 100; returned ids are sorted numerically.
        self.assertEqual(greedy_allocation({1: 1, 2: 2}, p, Decimal("100")), (1, 2))
        self.assertEqual(greedy_allocation({1: 0.5, 2: 2}, p, Decimal("100")), (1, 2))

    def test_receipt_verifies_and_detects_tampering(self):
        p = projects({1: 60, 2: 40, 3: 20})
        receipt = allocation_receipt({1: 5, 2: 4, 3: 3}, p, Decimal("90"))
        self.assertTrue(verify_receipt(receipt, p, Decimal("90")))
        self.assertEqual(receipt["selected"], [1, 3])
        bad = dict(receipt, spent=0.0)
        self.assertFalse(verify_receipt(bad, p, Decimal("90")))
        bad_selected = dict(receipt, selected=[3, 3])
        self.assertFalse(verify_receipt(bad_selected, p, Decimal("90")))

    def test_unknown_or_duplicate_project_rejected(self):
        p = projects({1: 10})
        with self.assertRaises(ValueError):
            greedy_allocation({}, p, Decimal("10"))
        with self.assertRaises(ValueError):
            allocation_receipt({1: 1}, p, Decimal("10"), selected=(1, 1))
        with self.assertRaises(ValueError):
            allocation_receipt({1: 1}, p, Decimal("10"), selected=(2,))

    def test_known_district_20_reference(self):
        instance = next(item for item in self.instances if item.district == 20)
        truth = build_truth(instance)
        self.assertEqual(truth.allocation, (162, 163, 164))
        self.assertEqual(
            sum(instance.projects[pid].cost for pid in truth.allocation),
            Decimal("400000.0"),
        )

    def test_every_corpus_reference_receipt_fits_budget(self):
        for instance in self.instances:
            truth = build_truth(instance)
            receipt = allocation_receipt(
                instance.computed_counts, instance.projects, instance.budget, truth.allocation
            )
            self.assertTrue(verify_receipt(receipt, instance.projects, instance.budget))
            self.assertTrue(receipt["within_budget"])
            self.assertTrue(receipt["selected"])

    def test_fractional_estimated_totals_rank_stably(self):
        p = projects({1: 10, 2: 10})
        self.assertEqual(greedy_allocation({1: 3.00000000001, 2: 3.0}, p, Decimal("10")), (1,))
        self.assertEqual(greedy_allocation({1: 3.00000000001, 2: 3.00000000002}, p, Decimal("10")), (2,))


if __name__ == "__main__":
    unittest.main()
