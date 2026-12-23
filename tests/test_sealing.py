import dataclasses
import inspect
import random
import unittest
from pathlib import Path

from pb_study.masking import MaskedView, mask_ballots
from pb_study.model import BundleModel
from pb_study.policy import choose_uncertainty, choose_uniform
from pb_study.pb_format import Voter, load_corpus

DATA = Path(__file__).resolve().parents[1] / "data" / "pabulib"


def _approval_dicts(trace):
    """Yield every dict in a public trace that carries an approvals field."""
    if isinstance(trace, dict):
        if "approvals" in trace:
            yield trace
        for value in trace.values():
            yield from _approval_dicts(value)
    elif isinstance(trace, list):
        for value in trace:
            yield from _approval_dicts(value)


class SealingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.instance = next(
            item for item in load_corpus(DATA) if item.district == 20
        )

    def test_masking_generator_takes_no_ballots(self):
        params = list(inspect.signature(mask_ballots).parameters)
        self.assertEqual(params, ["n_voters", "mask_rate", "seed"])
        self.assertEqual(mask_ballots(286, 0.7, 11), mask_ballots(286, 0.7, 11))
        with self.assertRaises(ValueError):
            mask_ballots(286, 1.0, 11)
        with self.assertRaises(ValueError):
            mask_ballots(286, 0.0, 11)

    def test_observed_view_excludes_hidden_ballots(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 1234)
        view = MaskedView.from_instance(self.instance, hidden)
        hidden_set = set(view.hidden_indices)
        self.assertTrue(hidden_set)
        self.assertEqual(set(view.observed_ballots), set(range(len(hidden))) - hidden_set)
        self.assertEqual(set(view.partial), hidden_set)
        trace = view.public_trace()
        self.assertEqual(trace["hidden_indices"], sorted(hidden_set))
        for entry in trace["observed_ballots"]:
            self.assertNotIn(entry["voter_index"], hidden_set)
        self.assertNotIn("ballots", trace)

    def test_public_trace_never_contains_unqueried_hidden_ballots(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 99)
        view = MaskedView.from_instance(self.instance, hidden)
        hidden_set = set(view.hidden_indices)
        observed_set = set(view.observed_ballots)
        trace = view.public_trace()
        for entry in _approval_dicts(trace):
            self.assertIn(entry["voter_index"], observed_set)
            self.assertNotIn(entry["voter_index"], hidden_set)

    def test_duplicate_and_invalid_replies_rejected(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 7)
        view = MaskedView.from_instance(self.instance, hidden)
        hidden_index = view.hidden_indices[0]
        pid = view.project_ids[0]
        view.record_reply(hidden_index, pid, 1)
        with self.assertRaises(ValueError):
            view.record_reply(hidden_index, pid, 0)
        with self.assertRaises(ValueError):
            view.record_reply(hidden_index, view.project_ids[1], 2)
        with self.assertRaises(ValueError):
            view.record_reply(next(iter(view.observed_ballots)), pid, 1)

    def test_policy_decision_is_invariant_to_hidden_ballot_contents(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 42)
        view = MaskedView.from_instance(self.instance, hidden)
        model = BundleModel(view)
        # Change every hidden ballot while keeping observed ballots and mask fixed.
        altered_voters = tuple(
            Voter(v.voter_id, frozenset() if hidden[i] else v.approvals)
            for i, v in enumerate(self.instance.voters)
        )
        altered = dataclasses.replace(self.instance, voters=altered_voters)
        altered_view = MaskedView.from_instance(altered, hidden)
        altered_model = BundleModel(altered_view)
        self.assertEqual(model.estimate_totals(), altered_model.estimate_totals())

        def action(view_obj, model_obj, policy):
            rng = random.Random(555)
            if policy == "uniform":
                return choose_uniform(view_obj, rng)
            return choose_uncertainty(
                view_obj,
                model_obj,
                self.instance.projects,
                self.instance.budget,
                rng,
                draws=8,
            )

        for policy in ("uniform", "uncertainty"):
            self.assertEqual(
                action(view, model, policy), action(altered_view, altered_model, policy)
            )

    def test_observed_ballot_change_does_change_model(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 42)
        view = MaskedView.from_instance(self.instance, hidden)
        model = BundleModel(view)
        observed_index = next(iter(view.observed_ballots))
        altered_voters = list(self.instance.voters)
        original = altered_voters[observed_index]
        pid = self.instance.project_ids[0]
        new_approvals = set(original.approvals)
        new_approvals.symmetric_difference_update({pid})
        altered_voters[observed_index] = Voter(original.voter_id, frozenset(new_approvals))
        altered = dataclasses.replace(self.instance, voters=tuple(altered_voters))
        altered_model = BundleModel(MaskedView.from_instance(altered, hidden))
        self.assertNotEqual(model.estimate_totals(), altered_model.estimate_totals())


if __name__ == "__main__":
    unittest.main()
