import tempfile
import unittest
from pathlib import Path

from pb_study.pb_format import load_corpus, parse_pb

DATA = Path(__file__).resolve().parents[1] / "data" / "pabulib"


class PabulibFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.instances = load_corpus(DATA)
        cls.by_district = {item.district: item for item in cls.instances}

    def test_twenty_toulouse_districts(self):
        self.assertEqual(len(self.instances), 20)
        self.assertEqual([item.district for item in self.instances], list(range(1, 21)))
        self.assertEqual(len(self.by_district[1].voters), 972)
        self.assertEqual(len(self.by_district[17].voters), 93)
        self.assertEqual(len(self.by_district[9].projects), 9)
        self.assertEqual(len(self.by_district[20].projects), 10)

    def test_all_instances_use_fixed_approval_greedy_domain(self):
        for instance in self.instances:
            self.assertEqual(instance.meta["vote_type"], "approval")
            self.assertEqual(instance.meta["rule"], "greedy")
            self.assertEqual(instance.budget, instance.budget.__class__("400000.0"))
            self.assertEqual(instance.computed_counts, {
                pid: project.reported_votes for pid, project in instance.projects.items()
            })
            self.assertTrue(all(voter.approvals for voter in instance.voters))

    def test_vote_lengths_and_ballot_uniqueness(self):
        for instance in self.instances:
            max_length = int(instance.meta["max_length"])
            self.assertTrue(all(1 <= len(v.approvals) <= max_length for v in instance.voters))
            ids = [v.voter_id for v in instance.voters]
            self.assertEqual(len(ids), len(set(ids)))

    def test_mutated_rule_is_rejected(self):
        original = self.by_district[20].path
        text = original.read_text(encoding="utf-8").replace("rule;greedy", "rule;greedy-custom", 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / original.name
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_pb(path)

    def test_duplicate_approval_is_rejected(self):
        original = self.by_district[20].path
        lines = original.read_text(encoding="utf-8").splitlines()
        index = lines.index("VOTES") + 2
        voter_id, vote = lines[index].split(";", 1)
        first = vote.split(",")[0]
        lines[index] = f"{voter_id};{first},{first}"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / original.name
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_pb(path)

    def test_bad_meta_count_is_rejected(self):
        original = self.by_district[20].path
        text = original.read_text(encoding="utf-8").replace("num_votes;286", "num_votes;285", 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / original.name
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_pb(path)


if __name__ == "__main__":
    unittest.main()
