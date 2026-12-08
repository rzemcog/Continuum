import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from experiments.r01 import Store


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = str(Path(self.directory.name) / "state.db")

    def child(self, code, expected=0):
        result = subprocess.run([sys.executable, "-c", code, self.path], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)

    def test_interrupted_matches_uninterrupted(self):
        with Store(self.path) as store:
            store.create("baseline")
            store.create("resumed")
            for delta in (3, -1, 8):
                store.apply("baseline", delta)
            store.apply("resumed", 3)
        self.child("from experiments.r01 import Store; import sys; "
                   "s=Store(sys.argv[1]); s.apply('resumed', -1); s.db.close()")
        with Store(self.path) as store:
            store.apply("resumed", 8)
            self.assertEqual(store.state("resumed"), (3, 10))
            self.assertEqual(store.history("baseline"), store.history("resumed"))

    def test_historical_fork_and_divergence(self):
        with Store(self.path) as store:
            store.create("root")
            store.apply("root", 5)
            store.apply("root", 7)
            store.fork("root", 1, "a")
            store.fork("root", 1, "b")
            self.assertEqual(store.state("a"), (0, 5))
            store.apply("a", 10)
            store.apply("b", -2)
            self.assertEqual(store.state("root"), (2, 12))
            self.assertEqual(store.state("a"), (1, 15))
            self.assertEqual(store.state("b"), (1, 3))
            store.fork("a", 1, "grandchild")
            self.assertEqual(store.state("grandchild"), (0, 15))
            self.assertEqual(store.lineage("grandchild"), [("a", 1), ("root", 1)])
            self.assertEqual(store.state("root", 1), (1, 5))
        with Store(self.path) as store:
            self.assertEqual(store.lineage("grandchild"), [("a", 1), ("root", 1)])

    def test_invalid_references_and_duplicate(self):
        with Store(self.path) as store:
            store.create("root")
            for parent, revision in (("missing", 0), ("root", 1)):
                with self.assertRaises(KeyError):
                    store.fork(parent, revision, "child")
            with self.assertRaises(KeyError):
                store.apply("missing", 1)
            with self.assertRaises(sqlite3.IntegrityError):
                store.fork("root", 0, "root")
            with self.assertRaises(TypeError):
                store.apply("root", 1.5)
            self.assertEqual(store.history("root"), [(0, 0, None)])
            store.create("child")

    def test_failed_fork_rolls_back(self):
        with Store(self.path) as store:
            store.create("root")
            store.db.execute("""CREATE TRIGGER fail_child BEFORE INSERT ON states
                WHEN NEW.entity='child' BEGIN SELECT RAISE(ABORT, 'injected'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                store.fork("root", 0, "child")
            self.assertIsNone(store.db.execute("SELECT id FROM entities WHERE id='child'").fetchone())
            store.db.execute("DROP TRIGGER fail_child")
            store.fork("root", 0, "child")
            self.assertEqual(store.state("child"), (0, 0))

    def test_process_exit_during_uncommitted_write(self):
        with Store(self.path) as store:
            store.create("root")
            store.apply("root", 4)
        # Exit after the first SQL statement of a fork, before its initial state or commit.
        self.child("from experiments.r01 import Store; import sys, os; "
                   "s=Store(sys.argv[1]); s.db.execute('BEGIN IMMEDIATE'); "
                   "s.db.execute(\"INSERT INTO entities VALUES ('child', 'root', 1)\"); os._exit(23)", 23)
        with Store(self.path) as store:
            self.assertIsNone(store.db.execute("SELECT id FROM entities WHERE id='child'").fetchone())
            self.assertEqual(store.state("root"), (1, 4))
            store.fork("root", 1, "child")
            self.assertEqual(store.state("child"), (0, 4))


if __name__ == "__main__":
    unittest.main()
