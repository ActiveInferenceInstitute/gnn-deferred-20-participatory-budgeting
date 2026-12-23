import json
import statistics
import unittest
from pathlib import Path

from pb_study.evaluator import build_truth
from pb_study.masking import mask_ballots
from pb_study.pb_format import load_corpus
from pb_study.study import (
    DATA_DIR,
    METRICS,
    POSTERIOR_DRAWS,
    SETTINGS,
    allocation_checks,
    collect_protocol_metadata,
    run_world,
    seed_values,
    summarize,
)

ROOT = Path(__file__).resolve().parents[1]


class StudyContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.instances = load_corpus(DATA_DIR)
        cls.by_district = {item.district: item for item in cls.instances}
        cls.instance = cls.by_district[20]

    def _world(self, policy, budget=12, seed=123):
        mask_seed, policy_seed = seed_values(SETTINGS[0], 20, 0)
        hidden = mask_ballots(len(self.instance.voters), 0.7, mask_seed)
        return hidden, run_world(
            self.instance,
            hidden,
            budget,
            policy,
            policy_seed,
            posterior_draws=POSTERIOR_DRAWS,
        )

    def test_protocol_metadata_pins_every_raw_file(self):
        protocol = collect_protocol_metadata(self.instances)
        self.assertEqual(len(protocol["data"]["instances"]), 20)
        self.assertEqual(
            [row["district"] for row in protocol["data"]["instances"]],
            list(range(1, 21)),
        )
        self.assertEqual(len({row["sha256"] for row in protocol["data"]["instances"]}), 20)
        self.assertEqual(
            sum(row["voters"] for row in protocol["data"]["instances"]), 7014
        )
        self.assertEqual(protocol["release_boundary"].split(".")[0], "Local exploratory pilot only")

    def test_allocation_checks_cover_all_districts(self):
        checks = allocation_checks(self.instances)
        self.assertEqual(len(checks), 20)
        self.assertEqual(sum(row["voters"] for row in checks), 7014)
        for row in checks:
            self.assertTrue(row["allocation"]["within_budget"])
            self.assertTrue(row["allocation"]["selected"])
            self.assertLessEqual(row["allocation"]["spent"], 400000.0 + 1e-9)

    def test_world_queries_are_valid_and_budgeted(self):
        hidden, result = self._world("uniform", budget=9)
        view = result["view"]
        self.assertEqual(len(view.queries), 9)
        self.assertEqual(result["metrics"]["queries_used"], 9)
        seen_cells = set()
        for query in view.queries:
            key = (query["voter_index"], query["project_id"])
            self.assertNotIn(key, seen_cells)
            seen_cells.add(key)
            self.assertTrue(view.hidden[query["voter_index"]])
            expected = int(query["project_id"] in self.instance.voters[query["voter_index"]].approvals)
            self.assertEqual(query["value"], expected)
        self.assertEqual(set(result["selected"]) - set(self.instance.projects), set())
        self.assertEqual(result["metrics"]["queries_budget"], 9)

    def test_world_is_deterministic_for_both_policies(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 98765)
        for policy in ("uniform", "uncertainty"):
            first = run_world(self.instance, hidden, 8, policy, 24680, posterior_draws=8)
            second = run_world(self.instance, hidden, 8, policy, 24680, posterior_draws=8)
            self.assertEqual(first["trace"], second["trace"])
            self.assertEqual(first["metrics"], second["metrics"])
            self.assertEqual(first["selected"], second["selected"])

    def test_uncertainty_policy_can_differ_from_uniform(self):
        hidden = mask_ballots(len(self.instance.voters), 0.7, 98765)
        a = run_world(self.instance, hidden, 20, "uniform", 24680, posterior_draws=8)
        b = run_world(self.instance, hidden, 20, "uncertainty", 24680, posterior_draws=8)
        self.assertEqual(len(a["view"].queries), len(b["view"].queries))
        self.assertNotEqual(a["view"].queries, b["view"].queries)

    def test_metric_ranges(self):
        for policy in ("uniform", "uncertainty"):
            _, result = self._world(policy, budget=7)
            metrics = result["metrics"]
            self.assertIn(metrics["exact_match"], (0, 1))
            for key in ("jaccard", "small_query_share", "rare_query_share", "query_yes_rate"):
                self.assertGreaterEqual(metrics[key], 0.0)
                self.assertLessEqual(metrics[key], 1.0)
            self.assertGreaterEqual(metrics["queries_used"], 0)
            self.assertLessEqual(metrics["queries_used"], 7)

    def test_public_trace_contains_only_queries_and_observed_ballots(self):
        hidden, result = self._world("uncertainty", budget=5)
        trace = result["trace"]
        self.assertEqual(trace["schema"], "pb-elicitation-public-view/v1")
        self.assertEqual(len(trace["observed_ballots"]), sum(not flag for flag in hidden))
        self.assertEqual(len(trace["queries"]), 5)
        self.assertEqual(trace["hidden_indices"], [i for i, flag in enumerate(hidden) if flag])
        self.assertEqual(set(trace), {
            "schema", "project_ids", "voter_count", "hidden_indices",
            "observed_ballots", "queries", "estimated_totals", "estimated_allocation",
        })

    def test_summarize_uses_district_as_paired_unit(self):
        rows = []
        # Two districts, two replicates, two policies for every setting.
        base = {metric: 0.1 for metric in METRICS}
        for setting in SETTINGS:
            for district in (1, 2):
                for replicate in (0, 1):
                    for policy in ("uniform", "uncertainty"):
                        row = {
                            "setting": setting["label"],
                            "role": setting["role"],
                            "mask_rate": setting["mask_rate"],
                            "query_budget": setting["query_budget"],
                            "district": district,
                            "replicate": replicate,
                            "policy": policy,
                        }
                        row.update(base)
                        row["exact_match"] = 0.0 if policy == "uniform" else (1.0 if district == 1 else 0.0)
                        rows.append(row)
        analysis = summarize(rows)
        summary = analysis["settings"]["primary-mask0.70-budget200"]["summary"]["exact_match"]
        self.assertEqual(summary["n_districts"], 2)
        self.assertEqual(summary["uniform_mean"], 0.0)
        self.assertEqual(summary["uncertainty_mean"], 0.5)
        self.assertEqual(summary["difference_uncertainty_minus_uniform"], 0.5)
        self.assertEqual(summary["districts_positive"], 1)
        self.assertEqual(summary["districts_tied"], 1)

    def test_setting_grid_is_fixed(self):
        self.assertEqual(
            [(s["mask_rate"], s["query_budget"], s["replicates"]) for s in SETTINGS],
            [(0.70, 200, 8), (0.50, 200, 4), (0.85, 200, 4), (0.70, 100, 4)],
        )
        self.assertEqual(SETTINGS[0]["role"], "primary")
        self.assertEqual(POSTERIOR_DRAWS, 32)


if __name__ == "__main__":
    unittest.main()
