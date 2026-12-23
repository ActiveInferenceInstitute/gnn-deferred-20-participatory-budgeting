import random
import unittest
from decimal import Decimal
from pathlib import Path

from pb_study.evaluator import build_truth, evaluate_world
from pb_study.masking import MaskedView
from pb_study.model import BundleModel
from pb_study.pb_format import Project, load_corpus

DATA = Path(__file__).resolve().parents[1] / "data" / "pabulib"


def _view():
    return MaskedView(
        project_ids=(1, 2, 3),
        hidden=(False, False, False, False, True, True),
        observed_ballots={
            0: (1,),
            1: (1,),
            2: (1, 2),
            3: (2,),
        },
        partial={4: {}, 5: {1: 1}},
    )


class BundleModelTests(unittest.TestCase):
    def test_conditional_probability_matches_laplace_counts(self):
        model = BundleModel(_view())
        # All four observed ballots, three approve project 1.
        self.assertAlmostEqual(model.conditional_probability(4, 1), 4 / 6)
        # Revealed project-1 approval restricts to three compatible ballots.
        self.assertAlmostEqual(model.conditional_probability(5, 1), 4 / 5)
        self.assertAlmostEqual(model.conditional_probability(5, 2), 2 / 5)
        self.assertAlmostEqual(model.conditional_probability(5, 3), 1 / 5)

    def test_estimate_totals_combines_observed_and_hidden(self):
        model = BundleModel(_view())
        totals = model.estimate_totals()
        self.assertAlmostEqual(totals[1], 3 + 4 / 6 + 4 / 5)
        self.assertAlmostEqual(totals[2], 2 + 3 / 6 + 2 / 5)
        self.assertAlmostEqual(totals[3], 0 + 1 / 6 + 1 / 5)

    def test_observing_a_cell_updates_model(self):
        model = BundleModel(_view())
        before = model.conditional_probability(4, 2)
        model.observe(4, 2, 1)
        after = model.conditional_probability(4, 2)
        self.assertNotEqual(before, after)
        # Revealed (project 2 = yes) leaves ballots [1,2], [2].
        self.assertAlmostEqual(after, 3 / 4)
        self.assertAlmostEqual(model.conditional_probability(4, 1), 2 / 4)

    def test_incompatible_revealed_bits_use_maximum_match_fallback(self):
        view = MaskedView(
            project_ids=(1, 2, 3),
            hidden=(False, False, True),
            observed_ballots={0: (1, 2), 1: (1,)},
            partial={2: {1: 1, 2: 1, 3: 1}},
        )
        model = BundleModel(view)
        # No observed ballot contains all three; both match at least 2 bits.
        compatible = model._compatible(((1, 1), (2, 1), (3, 1)))
        self.assertEqual(len(compatible), 1)
        self.assertEqual(compatible[0][0], frozenset({1, 2}))
        self.assertGreater(model.conditional_probability(2, 3), 0.0)
        self.assertLess(model.conditional_probability(2, 3), 1.0)

    def test_posterior_probabilities_are_deterministic_and_bounded(self):
        view = _view()
        model = BundleModel(view)
        projects = {
            pid: Project(pid, Decimal("10"), 0)
            for pid in view.project_ids
        }
        first = model.posterior_funded_probabilities(
            projects, Decimal("20"), random.Random(77), draws=16
        )
        second = model.posterior_funded_probabilities(
            projects, Decimal("20"), random.Random(77), draws=16
        )
        self.assertEqual(first, second)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in first.values()))
        self.assertAlmostEqual(sum(first.values()), 2.0, places=7)

    def test_zero_hidden_voters_gives_exact_probabilities(self):
        view = MaskedView(
            project_ids=(1, 2),
            hidden=(False, False, False),
            observed_ballots={0: (1,), 1: (1,), 2: (2,)},
            partial={},
        )
        model = BundleModel(view)
        projects = {1: Project(1, Decimal("10"), 0), 2: Project(2, Decimal("10"), 0)}
        probs = model.posterior_funded_probabilities(
            projects, Decimal("10"), random.Random(1), draws=4
        )
        self.assertEqual(probs, {1: 1.0, 2: 0.0})

    def test_evaluator_group_definitions_and_metrics(self):
        instance = next(item for item in load_corpus(DATA) if item.district == 20)
        truth = build_truth(instance)
        self.assertEqual(truth.allocation, (162, 163, 164))
        self.assertGreater(len(truth.small_group_indices), 0)
        self.assertEqual(len(truth.rare_project_ids), 2)
        self.assertGreater(len(truth.rare_group_indices), 0)
        hidden = tuple(i % 2 == 0 for i in range(len(instance.voters)))
        view = MaskedView.from_instance(instance, hidden)
        perfect = evaluate_world(instance, truth, truth.allocation, view)
        self.assertEqual(perfect["exact_match"], 1)
        self.assertEqual(perfect["jaccard"], 1.0)
        self.assertEqual(perfect["small_group_coverage_gap"], 0.0)
        self.assertEqual(perfect["rare_group_coverage_gap"], 0.0)
        altered = tuple(pid for pid in instance.project_ids if pid not in truth.allocation)
        worse = evaluate_world(instance, truth, altered, view)
        self.assertEqual(worse["exact_match"], 0)
        self.assertLess(worse["jaccard"], 1.0)


if __name__ == "__main__":
    unittest.main()
