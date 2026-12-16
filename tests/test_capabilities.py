import tempfile
import unittest
from pathlib import Path

from continuum.capabilities import (
    FunctionalPopulation,
    _filter_examples,
    _group_examples,
    compose_programs,
    execute_program,
    run_experiment,
    synthesize,
    validate_program,
)


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "capabilities.sqlite"

    def test_synthesis_recovers_complementary_programs(self):
        filter_program = synthesize(_filter_examples("status", ("open", "pending", "closed"), "status"))
        group_program = synthesize(_group_examples())
        self.assertEqual(filter_program["steps"], [
            {"op": "filter_eq", "field": "status", "value_param": "match_value"}
        ])
        self.assertEqual(group_program["steps"], [
            {"op": "group_sum", "key_field": "region", "value_field": "amount"}
        ])

    def test_composition_executes_bounded_pipeline(self):
        filter_program = synthesize(_filter_examples("status", ("open", "pending", "closed"), "status"))
        group_program = synthesize(_group_examples())
        program = compose_programs([filter_program, group_program])
        rows = [
            {"id": "a", "status": "ready", "region": "coast", "category": "alpha", "amount": 4, "units": 1},
            {"id": "b", "status": "closed", "region": "coast", "category": "beta", "amount": 7, "units": 2},
            {"id": "c", "status": "ready", "region": "ridge", "category": "gamma", "amount": 5, "units": 3},
        ]
        self.assertEqual(execute_program(program, rows, {"match_value": "ready"}), [
            {"key": "coast", "total": 4}, {"key": "ridge", "total": 5}
        ])

    def test_interpreter_rejects_untrusted_operations_and_bad_parameters(self):
        with self.assertRaisesRegex(ValueError, "unsupported operation"):
            validate_program({"version": 1, "steps": [{"op": "python", "source": "print(1)"}]})
        with self.assertRaisesRegex(ValueError, "unsupported filter_eq"):
            validate_program({"version": 1, "steps": [
                {"op": "filter_eq", "field": ["status"], "value_param": "match_value"}
            ]})
        program = {"version": 1, "steps": [
            {"op": "filter_eq", "field": "status", "value_param": "match_value"}
        ]}
        with self.assertRaisesRegex(ValueError, "missing parameter"):
            execute_program(program, [{"status": "open"}])

    def test_group_sum_preserves_large_integer_precision(self):
        program = {"version": 1, "steps": [
            {"op": "group_sum", "key_field": "region", "value_field": "amount"}
        ]}
        amount = 10 ** 10000
        self.assertEqual(
            execute_program(program, [{"region": "north", "amount": amount}]),
            [{"key": "north", "total": amount}],
        )

    def test_group_sum_rejects_float_overflow(self):
        program = {"version": 1, "steps": [
            {"op": "group_sum", "key_field": "region", "value_field": "amount"}
        ]}
        rows = [
            {"region": "north", "amount": 1.7e308},
            {"region": "north", "amount": 1.7e308},
        ]
        with self.assertRaisesRegex(ValueError, "non-finite total"):
            execute_program(program, rows)

    def test_synthesis_refuses_ambiguous_evidence(self):
        examples = _filter_examples("status", ("open", "pending", "closed"), "ambiguous")
        for example in examples:
            for row in example["rows"]:
                row["category"] = row["status"]
            example["expected"] = [
                row for row in example["rows"]
                if row["status"] == example["params"]["match_value"]
            ]
        with self.assertRaisesRegex(ValueError, "ambiguous synthesis"):
            synthesize(examples)

    def test_experiment_transfers_and_composes_with_lineage(self):
        result = run_experiment(self.path)
        conditions = result["conditions"]
        self.assertFalse(conditions["isolated"]["composed"])
        self.assertIsNone(conditions["isolated"]["composite_accuracy"])
        self.assertEqual(conditions["selective_transfer"]["composite_accuracy"]["passed"], 12)
        self.assertEqual(conditions["unrestricted_exchange"]["composite_accuracy"]["passed"], 12)
        self.assertGreater(
            conditions["unrestricted_exchange"]["payload_bytes"],
            conditions["selective_transfer"]["payload_bytes"],
        )
        self.assertIn("filter_category", conditions["unrestricted_exchange"]["capabilities"])
        self.assertNotIn("filter_category", conditions["selective_transfer"]["capabilities"])

        with FunctionalPopulation(self.path) as pop:
            selective_head = pop.head("selective-transfer")
            state = pop.get(selective_head)["state"]
            artifact_id = state["capabilities"]["group_sum_region"]
            artifact = pop.capability(artifact_id)
            self.assertEqual(artifact["source_branch"], "aggregation-specialist")
            self.assertEqual(pop.get(selective_head)["event"]["kind"], "capabilities_composed")
            self.assertEqual(pop.head("status-specialist"), result["lineage"]["status_specialist_head"])
            self.assertEqual(len(state["experience"]), 1)
            self.assertEqual(len(pop.get(pop.head("unrestricted-exchange"))["state"]["experience"]), 3)
            self.assertEqual(pop.integrity(), {"sqlite": "ok", "foreign_key_errors": []})
            with pop.db:
                pop.db.execute("UPDATE capability_artifacts SET body='{}' WHERE id=?", (artifact_id,))
            with self.assertRaisesRegex(ValueError, "capability artifact integrity failure"):
                pop.capability(artifact_id)


if __name__ == "__main__":
    unittest.main()
