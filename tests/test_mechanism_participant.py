import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from continuum.inheritance import Population
from continuum.mechanism_participant import EVALUATION, run
from continuum.mechanisms import CALIBRATION, CONFIRMATION, TARGET_ONLY, scenario
from continuum.workbench import DEV, TRAIN


class ParticipantTests(unittest.TestCase):
    def test_candidate_frozen_before_evaluation(self):
        proposal = {"question": "Does acquisition improve?", "criterion": "Target accuracy",
                    "reason": "Test greater tolerance of losses", "rule": TARGET_ONLY}
        raw = {"content": json.dumps(proposal), "model": "fixture", "usage": {"completion_tokens": 30}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "participant.sqlite"

            def decide(obs):
                self.assertEqual(len(obs["cases"]), 2)
                self.assertNotIn("evaluation", obs)
                self.assertEqual(set(obs["cases"][0]["options"][0]), {"development_delta", "calibration_accuracy"})
                with Population(path) as pop:
                    events = [json.loads(row[0])["event"]["kind"] for row in pop.db.execute("SELECT body FROM revisions")]
                    self.assertIn("rule_request", events)
                    self.assertNotIn("rule_response", events)
                return raw

            def checked_scenario(pop, seed):
                if seed >= 2000:
                    events = [json.loads(row[0])["event"] for row in pop.db.execute("SELECT body FROM revisions")]
                    self.assertTrue(any(event.get("name") == "candidate" and event["kind"] == "development_rule" for event in events))
                return scenario(pop, seed)

            with patch("continuum.mechanism_participant.scenario", side_effect=checked_scenario):
                result = run(path, decide, {"kind": "fixture"}, 2, 2)
            self.assertEqual(result["raw"], raw)
            self.assertEqual(result["proposal"], proposal)
            self.assertIsNone(result["error"])
            self.assertEqual(result["evaluation_summary"]["candidate"], result["evaluation_summary"]["target_only"])
            self.assertEqual([row["seed"] for row in result["evaluation"]], [2000, 2001])
            with Population(path) as pop:
                response = pop.get(result["response_revision"])
                self.assertEqual(response["parent"], result["request_revision"])
                self.assertEqual(response["event"]["raw"], raw)
                self.assertEqual(pop.get(result["rule_versions"]["candidate"])["parent"], result["response_revision"])

    def test_invalid_proposal_preserved_without_evaluation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.sqlite"
            raw = {"content": '{"rule":{"command":"anything"}}'}
            result = run(path, lambda obs: raw, {"kind": "fixture"}, 1, 1)
            self.assertIsNone(result["proposal"])
            self.assertEqual(result["error"]["type"], "ValueError")
            self.assertEqual(result["evaluation"], [])
            self.assertNotIn("candidate", result["rule_versions"])
            with Population(path) as pop:
                self.assertEqual(pop.get(result["response_revision"])["event"]["raw"], raw)
                self.assertFalse(any(name.startswith("s2000/") for (name,) in pop.db.execute("SELECT name FROM branches")))

    def test_evaluation_has_no_exact_phrase_overlap(self):
        current = {text for phrases in EVALUATION.values() for text in phrases}
        prior = {text for dataset in (DEV, TRAIN, CALIBRATION, CONFIRMATION) for phrases in dataset.values() for text in phrases}
        self.assertEqual(len(current), 18)
        self.assertFalse(current & prior)


if __name__ == "__main__":
    unittest.main()
