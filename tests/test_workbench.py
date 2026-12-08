import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO

from continuum.workbench import Archive, demo, model_decision, step, evaluate, DEV


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "archive.db"

    def test_acquisition_and_restore(self):
        result = demo(self.path, lambda _: {"action": "learn_router", "reason": "fixture"})
        self.assertEqual(result["active"], result["candidate"])
        self.assertEqual(result["test_before"], {"calculate": 0, "recall": 1, "search": 0})
        self.assertEqual(result["test_after"], {"calculate": 1, "recall": 1, "search": 1})
        with Archive(self.path) as archive:
            self.assertEqual(archive.get(result["root"])["state"], {})
            self.assertEqual(archive.get(result["active"])["parent"], result["root"])

    def test_keep_and_invalid_proposal(self):
        with Archive(self.path) as archive:
            root = archive.save(None, {}, {"kind": "root"})
            candidate, active = step(archive, root, lambda _: {"action": "keep", "reason": "fixture"})
            self.assertEqual(active, root)
            self.assertFalse(archive.get(candidate)["event"]["accepted"])
            count = archive.db.execute("SELECT count(*) FROM revisions").fetchone()[0]
            with self.assertRaises(ValueError):
                step(archive, root, lambda _: {"action": "execute_shell", "reason": "fixture"})
            self.assertEqual(archive.db.execute("SELECT count(*) FROM revisions").fetchone()[0], count)

    def test_integrity(self):
        with Archive(self.path) as archive:
            root = archive.save(None, {}, {"kind": "root"})
            with self.assertRaises(KeyError):
                archive.save("missing", {}, {})
            with archive.db:
                archive.db.execute("UPDATE revisions SET body='{}' WHERE id=?", (root,))
            with self.assertRaises(ValueError):
                archive.get(root)

    def test_model_protocol_mock(self):
        body = {"choices": [{"message": {"content": json.dumps({"action": "keep", "reason": "mock"})}}]}
        with patch("urllib.request.urlopen", return_value=BytesIO(json.dumps(body).encode())) as call:
            self.assertEqual(model_decision({"available_actions": ["keep"]}, "http://localhost:8000/v1", "example")["action"], "keep")
            request = call.call_args.args[0]
            self.assertEqual(request.full_url, "http://localhost:8000/v1/chat/completions")
            self.assertEqual(json.loads(request.data)["model"], "example")


if __name__ == "__main__":
    unittest.main()
