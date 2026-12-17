import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from continuum.exchange import (
    ExchangePopulation,
    _group_examples,
    _contract_matcher,
    _make_donor,
)
from continuum.capabilities import _filter_examples
from continuum.workbench import digest


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def _make_donor(self, filename="donor.sqlite", key_field="region"):
        path = self.root / filename
        capability_name = f"group_sum_{key_field}"
        with ExchangePopulation(path, archive_id=f"donor-{key_field}") as pop:
            root = pop.save(
                None,
                {"capabilities": {}, "experience": []},
                {"kind": "test_root", "archive_id": f"donor-{key_field}"},
            )
            pop.fork("specialist", root)
            learned = pop.learn("specialist", capability_name, _group_examples(key_field))
            package = pop.export_package("specialist", capability_name)
            self.assertEqual(pop.integrity(), {"sqlite": "ok", "foreign_key_errors": []})
        return path, package, learned["artifact"]

    @staticmethod
    def _redigest(package):
        core = {key: value for key, value in package.items() if key != "package_digest"}
        package["package_digest"] = digest(core)
        return package

    @staticmethod
    def _sha256(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def test_independent_import_adoption_and_composition_preserve_histories(self):
        donor_path, package, donor_artifact = self._make_donor()
        donor_hash = self._sha256(donor_path)
        recipient_path = self.root / "recipient.sqlite"

        with ExchangePopulation(recipient_path, archive_id="recipient-test") as pop:
            root = pop.save(
                None,
                {"capabilities": {}, "experience": []},
                {"kind": "test_root", "archive_id": "recipient-test"},
            )
            pop.fork("participant", root)
            local = pop.learn(
                "participant",
                "filter_status",
                _filter_examples("status", ("open", "pending", "closed"), "recipient"),
            )

            imported = pop.import_package(package)
            repeated = pop.import_package(package)
            self.assertFalse(imported["already_imported"])
            self.assertTrue(repeated["already_imported"])
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM capability_imports").fetchone()[0],
                1,
            )

            adopted = pop.adopt_imported("participant", imported["package_digest"])
            composed = pop.compose(
                "participant", ["filter_status", "group_sum_region"]
            )
            rows = [
                {"id": "a", "status": "ready", "region": "coast", "amount": 4},
                {"id": "b", "status": "closed", "region": "coast", "amount": 7},
                {"id": "c", "status": "ready", "region": "ridge", "amount": 5},
            ]
            self.assertEqual(
                pop.execute("participant", "composed", rows, {"match_value": "ready"}),
                [{"key": "coast", "total": 4}, {"key": "ridge", "total": 5}],
            )

            state = pop.get(pop.head("participant"))["state"]
            self.assertEqual(state["capabilities"]["filter_status"], local["artifact"])
            self.assertEqual(state["capabilities"]["group_sum_region"], donor_artifact)
            self.assertEqual(len(state["experience"]), 2)
            self.assertEqual(pop.get(composed["revision"])["parent"], adopted["revision"])

            donor_revision_ids = {
                item["revision_id"] for item in package["lineage"]
            }
            recipient_revision_ids = {
                row[0] for row in pop.db.execute("SELECT id FROM revisions")
            }
            self.assertFalse(donor_revision_ids & recipient_revision_ids)
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM imported_lineage").fetchone()[0],
                len(package["lineage"]),
            )
            with self.assertRaises(KeyError):
                pop.get(package["source_revision"])
            self.assertEqual(pop.capability(donor_artifact)["source_revision"], package["source_revision"])
            self.assertEqual(pop.integrity(), {"sqlite": "ok", "foreign_key_errors": []})

        self.assertEqual(self._sha256(donor_path), donor_hash)

    def test_package_tampering_is_rejected_before_archive_mutation(self):
        _, package, _ = self._make_donor()
        tampered = copy.deepcopy(package)
        tampered["artifact_body"]["program"]["steps"][0]["key_field"] = "category"

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            with self.assertRaisesRegex(ValueError, "package integrity failure"):
                pop.import_package(tampered)
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM capability_imports").fetchone()[0],
                0,
            )
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM capability_artifacts").fetchone()[0],
                0,
            )

    def test_malformed_empty_components_are_rejected_before_archive_mutation(self):
        _, package, _ = self._make_donor()
        tampered = copy.deepcopy(package)
        artifact = copy.deepcopy(tampered["artifact_body"])
        artifact["components"] = []
        tampered["artifact_body"] = artifact
        tampered["artifact_id"] = digest(artifact)
        self._redigest(tampered)

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            with self.assertRaisesRegex(ValueError, "simple synthesized capabilities only"):
                pop.import_package(tampered)
            for table in ("capability_imports", "imported_lineage", "capability_artifacts"):
                self.assertEqual(
                    pop.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],
                    0,
                )

    def test_import_rolls_back_if_post_insert_validation_fails(self):
        _, package, _ = self._make_donor()

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            def reject_artifact(_artifact_id):
                raise ValueError("forced artifact validation failure")

            pop.capability = reject_artifact
            with self.assertRaisesRegex(ValueError, "forced artifact validation failure"):
                pop.import_package(package)
            for table in ("capability_imports", "imported_lineage", "capability_artifacts"):
                self.assertEqual(
                    pop.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0],
                    0,
                )

    def test_unresolved_lineage_is_rejected_even_with_recomputed_package_digest(self):
        _, package, _ = self._make_donor()
        tampered = copy.deepcopy(package)
        tampered["lineage"] = tampered["lineage"][:-1]
        self._redigest(tampered)

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            with self.assertRaisesRegex(ValueError, "unresolved or cyclic capability lineage"):
                pop.import_package(tampered)
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM capability_imports").fetchone()[0],
                0,
            )

    def test_experience_tampering_is_rejected_even_with_recomputed_package_digest(self):
        _, package, _ = self._make_donor()
        tampered = copy.deepcopy(package)
        tampered["experience"]["examples"][0]["rows"][0]["amount"] += 1
        self._redigest(tampered)

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            with self.assertRaisesRegex(ValueError, "experience provenance does not match capability"):
                pop.import_package(tampered)
            self.assertEqual(
                pop.db.execute("SELECT COUNT(*) FROM capability_imports").fetchone()[0],
                0,
            )

    def test_adoption_revalidates_the_persisted_package(self):
        _, package, _ = self._make_donor()

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            root = pop.save(
                None,
                {"capabilities": {}, "experience": []},
                {"kind": "test_root"},
            )
            pop.fork("participant", root)
            imported = pop.import_package(package)
            head_before = pop.head("participant")
            with pop.db:
                pop.db.execute(
                    "UPDATE capability_imports SET body='{}' WHERE package_digest=?",
                    (imported["package_digest"],),
                )

            with self.assertRaisesRegex(ValueError, "invalid capability package fields"):
                pop.adopt_imported("participant", imported["package_digest"])
            self.assertEqual(pop.head("participant"), head_before)

    def test_adoption_rejects_tampered_persisted_payload_size(self):
        _, package, _ = self._make_donor()

        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            root = pop.save(
                None,
                {"capabilities": {}, "experience": []},
                {"kind": "test_root"},
            )
            pop.fork("participant", root)
            imported = pop.import_package(package)
            head_before = pop.head("participant")
            with pop.db:
                pop.db.execute(
                    "UPDATE capability_imports SET payload_bytes=payload_bytes+1 "
                    "WHERE package_digest=?",
                    (imported["package_digest"],),
                )

            with self.assertRaisesRegex(ValueError, "stored capability package size mismatch"):
                pop.adopt_imported("participant", imported["package_digest"])
            self.assertEqual(pop.head("participant"), head_before)

    def test_contract_matcher_selects_only_one_exact_missing_suffix(self):
        local = {"version": 1, "steps": [
            {"op": "filter_eq", "field": "status", "value_param": "match_value"}
        ]}
        goal = {"version": 1, "steps": local["steps"] + [
            {"op": "group_sum", "key_field": "region", "value_field": "amount"}
        ]}
        region = {"package_digest": "region", "program": {"version": 1, "steps": [
            {"op": "group_sum", "key_field": "region", "value_field": "amount"}
        ]}}
        category = {"package_digest": "category", "program": {"version": 1, "steps": [
            {"op": "group_sum", "key_field": "category", "value_field": "amount"}
        ]}}

        self.assertEqual(_contract_matcher(goal, local, [category, region]), [region])
        self.assertEqual(_contract_matcher(goal, local, [category]), [])
        self.assertEqual(_contract_matcher(goal, local, [region, copy.deepcopy(region)]), [])
        with self.assertRaisesRegex(ValueError, "not a prefix"):
            _contract_matcher(goal, category["program"], [region])

    def test_donor_export_preserves_archive_bytes_after_connection_close(self):
        donor = _make_donor(
            self.root / "donor-export.sqlite",
            "donor-export-test",
            "group_sum_region",
            "region",
        )
        self.assertEqual(
            donor["hash_before_export"], donor["hash_after_export_closed"]
        )

    def test_archive_id_and_package_version_are_strict(self):
        invalid_path = self.root / "invalid.sqlite"
        with self.assertRaisesRegex(ValueError, "invalid archive_id"):
            ExchangePopulation(invalid_path, archive_id="")
        self.assertFalse(invalid_path.exists())

        existing_path = self.root / "existing.sqlite"
        with ExchangePopulation(existing_path, archive_id="original"):
            pass
        with self.assertRaisesRegex(ValueError, "does not match the existing archive"):
            ExchangePopulation(existing_path, archive_id="different")
        existing_path.unlink()

        _, package, _ = self._make_donor()
        tampered = copy.deepcopy(package)
        tampered["version"] = True
        self._redigest(tampered)
        with ExchangePopulation(self.root / "recipient.sqlite", archive_id="recipient") as pop:
            with self.assertRaisesRegex(ValueError, "unsupported capability package format"):
                pop.import_package(tampered)


if __name__ == "__main__":
    unittest.main()
