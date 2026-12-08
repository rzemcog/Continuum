import tempfile
import unittest
from pathlib import Path

from continuum.inheritance import Population, experiment


class InheritanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "population.db"

    def test_selective_inheritance_and_order_controls(self):
        result = experiment(self.path)
        with Population(self.path) as pop:
            original = pop.get(result["recipient"])["state"]["modules"]
            self.assertEqual(set(original), {"calculate"})
            good = result["donors"]["good"]["modules"]["search"]
            for order in ("good-first", "corrupt-first"):
                condition = result["conditions"][f"{order}/selective"]
                self.assertEqual(pop.head(f"{order}/selective"), condition["active"])
                self.assertEqual(condition["modules"], {**original, "search": good})
                self.assertEqual(sum(event["accepted"] for event in condition["events"]), 1)
                for event in condition["events"]:
                    self.assertEqual(pop.get(event["candidate"])["event"]["accepted"], event["accepted"])
                self.assertEqual(result["conditions"][f"{order}/never"]["modules"], original)
            self.assertNotEqual(result["conditions"]["good-first/always"]["modules"], result["conditions"]["corrupt-first/always"]["modules"])
            self.assertEqual(pop.head("recipient"), result["recipient"])

    def test_history_removal_and_stale_parent(self):
        with Population(self.path) as pop:
            root = pop.fork("one")
            learned = pop.learn("one", "calculate")["active"]
            pop.fork("old", root)
            self.assertEqual(pop.get(pop.head("old"))["state"], {"modules": {}})
            artifact = pop.get(learned)["state"]["modules"]["calculate"]
            rejected = pop.remove("one", "calculate", "selective")
            self.assertFalse(rejected["accepted"])
            removed = pop.remove("one", "calculate", "always")
            self.assertTrue(removed["accepted"])
            self.assertEqual(pop.get(pop.head("one"))["state"], {"modules": {}})
            self.assertEqual(pop.get(learned)["state"]["modules"]["calculate"], artifact)
            with self.assertRaisesRegex(ValueError, "stale branch head"):
                pop.transition("one", learned, "calculate", None, "remove", "always")
            self.assertEqual(pop.head("one"), removed["active"])

    def test_invalid_source_and_artifact_integrity(self):
        with Population(self.path) as pop:
            root = pop.fork("root")
            pop.fork("recipient", root)
            learned = pop.learn("root", "search")["active"]
            artifact = pop.get(learned)["state"]["modules"]["search"]
            parent = pop.head("recipient")
            with self.assertRaisesRegex(ValueError, "not attached"):
                pop.transition("recipient", parent, "search", artifact, "adopt", "always", root)
            with pop.db:
                pop.db.execute("UPDATE artifacts SET body='{}' WHERE id=?", (artifact,))
            with self.assertRaisesRegex(ValueError, "artifact integrity failure"):
                pop.adopt("recipient", "search", learned, "always")
            self.assertEqual(pop.head("recipient"), parent)


if __name__ == "__main__":
    unittest.main()
