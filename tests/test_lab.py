import json
import tempfile
import unittest
from pathlib import Path

from continuum.lab import Lab, validate_decision


def decision(action, criterion="Preserve an alternative even if it is worse"):
    return {"question": "What happens to the recipient?", "criterion": criterion, "reason": "Compare competing trajectories", "action": action}


def scripted(*actions):
    proposals = iter(actions)
    return lambda obs: {"content": json.dumps(next(proposals))}


class LabTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "lab.db"

    def test_decisions_observations_and_alternatives_survive_reopening(self):
        with Lab(self.path) as lab:
            history = lab.run(scripted(decision({"kind": "adopt", "role": "search", "source": "donor-b"}), decision({"kind": "select", "branch": "experiment-1"})), {"kind": "fixture"}, 2, 100)
            self.assertEqual(lab.selected(), "experiment-1")
            self.assertEqual(history[0]["decision"]["criterion"], "Preserve an alternative even if it is worse")
            self.assertLess(history[0]["result"]["after"]["development_scores"]["recall"], history[0]["result"]["before"]["development_scores"]["recall"])
            self.assertEqual(history[0]["observation"]["external_limits"]["max_calls_this_run"], 2)
            self.assertEqual(history[0]["observation"]["external_limits"]["http_socket_timeout_seconds"], 600)
        with Lab(self.path) as lab:
            self.assertEqual(lab.selected(), "experiment-1")
            self.assertEqual(lab.measure("participant")["development_scores"]["recall"], 1)
            history = lab.run(scripted(decision({"kind": "probe", "branches": ["participant", "experiment-1"], "phrases": ["remember the project"]}), decision({"kind": "stop"})), {"kind": "fixture"}, 4, 100)
            self.assertEqual(len(history), 4)
            self.assertEqual(len(history[2]["result"]["measurements"]), 2)
            self.assertTrue(history[3]["result"]["stopped"])

    def test_invalid_proposals_and_mechanism_research(self):
        with Lab(self.path) as lab:
            history = lab.run(scripted(decision({"kind": "shell", "command": "anything"}), decision({"kind": "propose_mechanism", "design": "Compare uncertainty sampling with random sampling."})), {"kind": "fixture"}, 2, 100)
            self.assertIn("raw", history[0])
            self.assertIsNone(history[0]["decision"])
            self.assertEqual(history[0]["result"]["error"], "ValueError")
            self.assertFalse(history[1]["result"]["executed"])
            self.assertEqual(lab.selected(), "participant")

    def test_schema_rejects_resource_overrides(self):
        with self.assertRaises(ValueError):
            validate_decision(decision({"kind": "learn", "role": "search", "max_calls": 9999}))
        with Lab(self.path) as lab:
            with self.assertRaises(ValueError):
                lab.run(lambda _: None, {"kind": "fixture"}, 17, 100)
            with self.assertRaises(ValueError):
                lab.run(lambda _: None, {"kind": "fixture"}, 1, 100, timeout=601)
            self.assertEqual(lab.history(), [])


if __name__ == "__main__":
    unittest.main()
