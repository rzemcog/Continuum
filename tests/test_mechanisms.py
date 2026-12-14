import tempfile
import unittest
from pathlib import Path

from continuum.inheritance import Population
from continuum.mechanisms import (FEATURES, SELECTIVE, TARGET_ONLY, choose,
                                  experiment, validate_rule)


class MechanismTests(unittest.TestCase):
    def test_rule_changes_choice_and_tie_keeps_parent(self):
        options = [{"delta": dict.fromkeys(FEATURES, 0)},
                   {"delta": {"target": 1, "retained": -0.5, "recall": 0}},
                   {"delta": {"target": 0.5, "retained": 0, "recall": 0}}]
        self.assertEqual(choose(options, SELECTIVE), 2)
        self.assertEqual(choose(options, TARGET_ONLY), 1)
        self.assertEqual(choose(options[:1] * 2, SELECTIVE), 0)

    def test_schema_rejects_nonfinite_and_extra_fields(self):
        for value in (float("nan"), float("inf"), True, 5, -1, 10**400):
            rule = {"weights": dict.fromkeys(FEATURES, value), "floors": dict.fromkeys(FEATURES, 0)}
            with self.assertRaises(ValueError):
                validate_rule(rule)
        with self.assertRaises(ValueError):
            validate_rule({**SELECTIVE, "command": "anything"})

    def test_reproducibility_and_preserved_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.sqlite"
            second = Path(tmp) / "second.sqlite"
            a = experiment(first, TARGET_ONLY, 2, 2)
            b = experiment(second, TARGET_ONLY, 2, 2)
            self.assertEqual(a, b)
            self.assertEqual(a["candidate_origin"], "operator-supplied JSON")
            self.assertEqual(a["confirmation_summary"]["candidate"], a["confirmation_summary"]["target_only"])
            with Population(first) as pop:
                for case in a["calibration"] + a["confirmation"]:
                    parent = case["options"][0]["revision"]
                    self.assertEqual(pop.head(f's{case["seed"]}/recipient'), parent)
                    self.assertEqual(len(pop.get(parent)["state"]["modules"]), 1)
                    for option in case["options"][1:]:
                        self.assertEqual(len(pop.get(option["revision"])["state"]["modules"]), 2)
                self.assertEqual(pop.get(a["rule_versions"]["candidate"])["state"]["rule"], TARGET_ONLY)
                self.assertEqual(pop.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(pop.db.execute("PRAGMA foreign_key_check").fetchall(), [])
            with self.assertRaises(ValueError):
                experiment(first, calibration_count=1, confirmation_count=1)


if __name__ == "__main__":
    unittest.main()
