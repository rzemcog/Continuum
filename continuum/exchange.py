"""Independent-archive capability exchange for the R09 Continuum pilot."""

import argparse
import copy
import hashlib
import json
import random
import re
from pathlib import Path

from continuum.capabilities import (
    FunctionalPopulation,
    _filter_examples,
    evaluate_program,
    execute_program,
    synthesize,
)
from continuum.workbench import canonical, digest


PACKAGE_FORMAT = "continuum.capability_package"
PACKAGE_VERSION = 1
MAX_PACKAGE_BYTES = 256_000
MAX_LINEAGE_REVISIONS = 128
REVISION_PATTERN = re.compile(r"^[0-9a-f]{64}$")
ARCHIVE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class ExchangePopulation(FunctionalPopulation):
    """Functional participant with immutable packages from separate archives."""

    def __init__(self, path, archive_id=None):
        if archive_id is not None and (
            not isinstance(archive_id, str)
            or not ARCHIVE_PATTERN.fullmatch(archive_id)
        ):
            raise ValueError("invalid archive_id")
        super().__init__(path)
        try:
            with self.db:
                self.db.execute(
                    "CREATE TABLE IF NOT EXISTS archive_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
                )
                self.db.execute(
                    "CREATE TABLE IF NOT EXISTS capability_imports ("
                    "package_digest TEXT PRIMARY KEY, source_archive_id TEXT NOT NULL, "
                    "source_branch TEXT NOT NULL, source_revision TEXT NOT NULL, "
                    "capability_name TEXT NOT NULL, artifact_id TEXT NOT NULL, "
                    "payload_bytes INTEGER NOT NULL, body TEXT NOT NULL)"
                )
                self.db.execute(
                    "CREATE TABLE IF NOT EXISTS imported_lineage ("
                    "source_archive_id TEXT NOT NULL, revision_id TEXT NOT NULL, "
                    "parent_revision_id TEXT, PRIMARY KEY(source_archive_id, revision_id))"
                )
            row = self.db.execute(
                "SELECT value FROM archive_meta WHERE key='archive_id'"
            ).fetchone()
            if row:
                if archive_id is not None and row[0] != archive_id:
                    raise ValueError("archive_id does not match the existing archive")
                self.archive_id = row[0]
            else:
                selected = (
                    archive_id
                    if archive_id is not None
                    else hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:32]
                )
                if not isinstance(selected, str) or not ARCHIVE_PATTERN.fullmatch(selected):
                    raise ValueError("invalid archive_id")
                with self.db:
                    self.db.execute(
                        "INSERT INTO archive_meta(key, value) VALUES ('archive_id', ?)",
                        (selected,),
                    )
                self.archive_id = selected
        except Exception:
            self.db.close()
            raise

    def _has_revision_reference(self, artifact_id, revision_id):
        try:
            self.get(revision_id)
            return True
        except KeyError:
            return self.db.execute(
                "SELECT 1 FROM capability_imports AS packages "
                "JOIN imported_lineage AS lineage "
                "ON lineage.source_archive_id=packages.source_archive_id "
                "WHERE packages.artifact_id=? AND lineage.revision_id=? LIMIT 1",
                (artifact_id, revision_id),
            ).fetchone() is not None

    def capability(self, artifact_id):
        row = self.db.execute(
            "SELECT body FROM capability_artifacts WHERE id=?", (artifact_id,)
        ).fetchone()
        if row is None:
            raise KeyError(artifact_id)
        body = json.loads(row[0])
        if digest(body) != artifact_id:
            raise ValueError("capability artifact integrity failure")
        from continuum.capabilities import validate_program

        validate_program(body["program"])
        for revision_key in ("source_revision", "learned_at_revision"):
            if revision_key in body and not self._has_revision_reference(
                artifact_id, body[revision_key]
            ):
                raise ValueError(
                    f"unresolved capability lineage reference: {body[revision_key]}"
                )
        for component_id in body.get("components", {}).values():
            self.capability(component_id)
        return body

    def export_package(self, branch, capability_name):
        """Export one locally learned capability with its experience and lineage refs."""
        head = self.head(branch)
        state = self.get(head)["state"]
        artifact_id = state.get("capabilities", {}).get(capability_name)
        if artifact_id is None:
            raise KeyError(capability_name)
        artifact = self.capability(artifact_id)
        if artifact.get("kind") != "synthesized_program_v1" or artifact.get("components"):
            raise ValueError("package v1 exports simple synthesized capabilities only")
        source_revision = artifact.get("source_revision")
        if source_revision != artifact.get("learned_at_revision"):
            raise ValueError("package v1 requires one local learning revision")
        if artifact.get("source_branch") != branch:
            raise ValueError("capability source branch does not match export branch")

        experience = next(
            (
                item
                for item in state.get("experience", [])
                if item.get("digest") == artifact.get("training_digest")
            ),
            None,
        )
        if experience is None:
            raise ValueError("capability experience provenance is unavailable")
        if (
            experience.get("skill_name") != capability_name
            or experience.get("source_branch") != branch
            or experience.get("source_revision") != source_revision
            or digest(experience.get("examples")) != experience.get("digest")
            or experience.get("digest") != artifact.get("training_digest")
        ):
            raise ValueError("capability experience provenance is inconsistent")

        lineage = []
        current = source_revision
        while current is not None:
            if len(lineage) >= MAX_LINEAGE_REVISIONS:
                raise ValueError("capability lineage exceeds package limit")
            revision = self.get(current)
            parent = revision["parent"]
            lineage.append(
                {"revision_id": current, "parent_revision_id": parent}
            )
            current = parent

        core = {
            "format": PACKAGE_FORMAT,
            "version": PACKAGE_VERSION,
            "source_archive_id": self.archive_id,
            "source_branch": branch,
            "source_revision": source_revision,
            "capability_name": capability_name,
            "artifact_id": artifact_id,
            "artifact_body": copy.deepcopy(artifact),
            "experience": copy.deepcopy(experience),
            "lineage": lineage,
        }
        package = {**core, "package_digest": digest(core)}
        if len(canonical(package).encode("utf-8")) > MAX_PACKAGE_BYTES:
            raise ValueError("capability package exceeds size limit")
        return package

    def _validate_package(self, package):
        required = {
            "format", "version", "source_archive_id", "source_branch",
            "source_revision", "capability_name", "artifact_id", "artifact_body",
            "experience", "lineage", "package_digest",
        }
        if not isinstance(package, dict) or set(package) != required:
            raise ValueError("invalid capability package fields")
        if len(canonical(package).encode("utf-8")) > MAX_PACKAGE_BYTES:
            raise ValueError("capability package exceeds size limit")
        core = {key: value for key, value in package.items() if key != "package_digest"}
        if (
            package["format"] != PACKAGE_FORMAT
            or type(package["version"]) is not int
            or package["version"] != PACKAGE_VERSION
        ):
            raise ValueError("unsupported capability package format")
        if not isinstance(package["package_digest"], str) or digest(core) != package["package_digest"]:
            raise ValueError("capability package integrity failure")

        source_archive_id = package["source_archive_id"]
        if (
            not isinstance(source_archive_id, str)
            or not ARCHIVE_PATTERN.fullmatch(source_archive_id)
            or source_archive_id == self.archive_id
        ):
            raise ValueError("invalid or non-independent source archive")
        if not isinstance(package["source_branch"], str) or not package["source_branch"]:
            raise ValueError("invalid source branch")
        if not isinstance(package["capability_name"], str) or not package["capability_name"]:
            raise ValueError("invalid capability name")
        if not isinstance(package["artifact_id"], str) or not REVISION_PATTERN.fullmatch(
            package["artifact_id"]
        ):
            raise ValueError("invalid artifact id")

        artifact = package["artifact_body"]
        if not isinstance(artifact, dict) or digest(artifact) != package["artifact_id"]:
            raise ValueError("capability artifact integrity failure")
        components = artifact.get("components", {})
        if (
            artifact.get("kind") != "synthesized_program_v1"
            or not isinstance(components, dict)
            or components
        ):
            raise ValueError("package v1 accepts simple synthesized capabilities only")
        from continuum.capabilities import validate_program

        validate_program(artifact.get("program"))
        source_revision = package["source_revision"]
        if (
            not isinstance(source_revision, str)
            or not REVISION_PATTERN.fullmatch(source_revision)
            or artifact.get("source_revision") != source_revision
            or artifact.get("learned_at_revision") != source_revision
            or artifact.get("source_branch") != package["source_branch"]
        ):
            raise ValueError("capability source lineage does not match package")

        experience = package["experience"]
        if not isinstance(experience, dict) or set(experience) != {
            "skill_name", "digest", "examples", "source_branch", "source_revision"
        }:
            raise ValueError("invalid experience provenance")
        if (
            experience["skill_name"] != package["capability_name"]
            or experience["source_branch"] != package["source_branch"]
            or experience["source_revision"] != source_revision
            or experience["digest"] != artifact.get("training_digest")
            or digest(experience["examples"]) != experience["digest"]
        ):
            raise ValueError("experience provenance does not match capability")
        if canonical(synthesize(experience["examples"])) != canonical(artifact["program"]):
            raise ValueError("experience does not reproduce the capability")

        lineage = package["lineage"]
        if not isinstance(lineage, list) or not 1 <= len(lineage) <= MAX_LINEAGE_REVISIONS:
            raise ValueError("invalid capability lineage")
        by_id = {}
        for item in lineage:
            if not isinstance(item, dict) or set(item) != {
                "revision_id", "parent_revision_id"
            }:
                raise ValueError("invalid lineage entry")
            revision_id = item["revision_id"]
            parent_id = item["parent_revision_id"]
            if not isinstance(revision_id, str) or not REVISION_PATTERN.fullmatch(revision_id):
                raise ValueError("invalid lineage revision id")
            if parent_id is not None and (
                not isinstance(parent_id, str) or not REVISION_PATTERN.fullmatch(parent_id)
            ):
                raise ValueError("invalid lineage parent id")
            if revision_id in by_id:
                raise ValueError("duplicate lineage revision")
            by_id[revision_id] = parent_id

        if lineage[0]["revision_id"] != source_revision:
            raise ValueError("lineage does not start at the capability source revision")
        visited = set()
        current = source_revision
        while True:
            if current in visited or current not in by_id:
                raise ValueError("unresolved or cyclic capability lineage")
            visited.add(current)
            parent = by_id[current]
            if parent is None:
                break
            current = parent
        if visited != set(by_id):
            raise ValueError("capability lineage contains disconnected revisions")

        return core

    def import_package(self, package):
        """Validate and persist an immutable package without merging source history."""
        core = self._validate_package(package)
        package_digest = package["package_digest"]
        body_text = canonical(package)
        existing = self.db.execute(
            "SELECT body FROM capability_imports WHERE package_digest=?",
            (package_digest,),
        ).fetchone()
        if existing:
            if existing[0] != body_text:
                raise ValueError("package digest collision")
            return {
                "package_digest": package_digest,
                "artifact_id": package["artifact_id"],
                "payload_bytes": len(body_text.encode("utf-8")),
                "already_imported": True,
            }

        for item in package["lineage"]:
            existing_lineage = self.db.execute(
                "SELECT parent_revision_id FROM imported_lineage "
                "WHERE source_archive_id=? AND revision_id=?",
                (package["source_archive_id"], item["revision_id"]),
            ).fetchone()
            if existing_lineage and existing_lineage[0] != item["parent_revision_id"]:
                raise ValueError("conflicting imported lineage reference")

        existing_artifact = self.db.execute(
            "SELECT body FROM capability_artifacts WHERE id=?",
            (package["artifact_id"],),
        ).fetchone()
        artifact_text = canonical(package["artifact_body"])
        if existing_artifact and existing_artifact[0] != artifact_text:
            raise ValueError("capability artifact id collision")

        with self.db:
            self.db.execute(
                "INSERT INTO capability_imports VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    package_digest,
                    package["source_archive_id"],
                    package["source_branch"],
                    package["source_revision"],
                    package["capability_name"],
                    package["artifact_id"],
                    len(body_text.encode("utf-8")),
                    body_text,
                ),
            )
            for item in package["lineage"]:
                self.db.execute(
                    "INSERT OR IGNORE INTO imported_lineage VALUES (?, ?, ?)",
                    (
                        package["source_archive_id"],
                        item["revision_id"],
                        item["parent_revision_id"],
                    ),
                )
            self.db.execute(
                "INSERT OR IGNORE INTO capability_artifacts VALUES (?, ?)",
                (package["artifact_id"], artifact_text),
            )
            self.capability(package["artifact_id"])
        return {
            "package_digest": package_digest,
            "artifact_id": package["artifact_id"],
            "payload_bytes": len(body_text.encode("utf-8")),
            "already_imported": False,
        }

    def adopt_imported(self, branch, package_digest):
        row = self.db.execute(
            "SELECT body, payload_bytes FROM capability_imports WHERE package_digest=?",
            (package_digest,),
        ).fetchone()
        if row is None:
            raise KeyError(package_digest)
        package = json.loads(row[0])
        self._validate_package(package)
        if package.get("package_digest") != package_digest:
            raise ValueError("stored capability package digest mismatch")
        payload_bytes = len(canonical(package).encode("utf-8"))
        if type(row[1]) is not int or row[1] != payload_bytes:
            raise ValueError("stored capability package size mismatch")
        artifact_id = package["artifact_id"]
        capability_name = package["capability_name"]
        self.capability(artifact_id)
        parent = self.head(branch)
        state = self._state(branch)
        if capability_name in state["capabilities"]:
            raise ValueError("capability already exists on recipient")

        experience = copy.deepcopy(package["experience"])
        existing_experience = next(
            (item for item in state["experience"] if item["digest"] == experience["digest"]),
            None,
        )
        if existing_experience and canonical(existing_experience) != canonical(experience):
            raise ValueError("conflicting experience provenance")
        if existing_experience is None:
            state["experience"].append(experience)
        state["capabilities"][capability_name] = artifact_id
        revision = self._advance(branch, parent, state, {
            "kind": "capability_adopted_from_package",
            "capability": capability_name,
            "artifact": artifact_id,
            "source_archive_id": package["source_archive_id"],
            "source_branch": package["source_branch"],
            "source_revision": package["source_revision"],
            "experience_digest": experience["digest"],
            "package_digest": package_digest,
            "payload_bytes": payload_bytes,
        })
        return {
            "revision": revision,
            "artifact_id": artifact_id,
            "capability_name": capability_name,
            "payload_bytes": payload_bytes,
            "source_archive_id": package["source_archive_id"],
        }


def _group_examples(key_field):
    scenarios = [
        [
            ("north", "alpha", 3, 1), ("north", "beta", 8, 4),
            ("south", "alpha", 6, 2), ("east", "gamma", 5, 3),
            ("south", "beta", 2, 5), ("east", "alpha", 9, 2),
        ],
        [
            ("west", "gamma", 11, 2), ("north", "beta", 4, 5),
            ("west", "alpha", 7, 1), ("south", "gamma", 13, 3),
            ("north", "alpha", 10, 2), ("south", "beta", 3, 4),
        ],
        [
            ("east", "beta", 12, 4), ("coast", "alpha", 5, 2),
            ("east", "gamma", 4, 1), ("coast", "gamma", 14, 5),
            ("ridge", "beta", 6, 3), ("ridge", "alpha", 9, 2),
        ],
    ]
    examples = []
    for index, scenario in enumerate(scenarios):
        rows = [
            {
                "id": f"{key_field}-{index}-{offset}",
                "status": ("open", "closed")[offset % 2],
                "region": region,
                "category": category,
                "amount": amount,
                "units": units,
            }
            for offset, (region, category, amount, units) in enumerate(scenario)
        ]
        totals = {}
        for row in rows:
            key = row[key_field]
            totals[key] = totals.get(key, 0) + row["amount"]
        examples.append({
            "rows": rows,
            "params": {},
            "expected": [
                {"key": key, "total": totals[key]} for key in sorted(totals)
            ],
        })
    return examples


def _task_cases(task, count=12):
    rng = random.Random(93017 + task["index"])
    filter_field = task["filter_field"]
    group_field = task["group_field"]
    targets = ("ready", "queued", "review") if filter_field == "status" else (
        "alpha", "beta", "gamma"
    )
    cases = []
    for index in range(count):
        target = targets[index % len(targets)]
        rows = []
        for offset in range(12):
            status = target if filter_field == "status" and offset in (0, 3, 6, 9) else rng.choice(
                ("ready", "queued", "review")
            )
            category = target if filter_field == "category" and offset in (0, 3, 6, 9) else rng.choice(
                ("alpha", "beta", "gamma")
            )
            rows.append({
                "id": f"{task['name']}-{index}-{offset}",
                "status": status,
                "category": category,
                "region": rng.choice(("coast", "metro", "ridge")),
                "amount": rng.randint(2, 23),
                "units": rng.randint(1, 7),
            })
        filtered = [row for row in rows if row[filter_field] == target]
        totals = {}
        for row in filtered:
            key = row[group_field]
            totals[key] = totals.get(key, 0) + row["amount"]
        cases.append({
            "id": f"{task['name']}-{index:02d}",
            "rows": rows,
            "params": {"match_value": target},
            "expected": [
                {"key": key, "total": totals[key]} for key in sorted(totals)
            ],
            "expected_filter": filtered,
        })
    return cases


def _contract_matcher(goal_program, local_program, offers):
    goal_steps = goal_program["steps"]
    local_steps = local_program["steps"]
    if goal_steps[:len(local_steps)] != local_steps:
        raise ValueError("local capability is not a prefix of the task program")
    missing_steps = goal_steps[len(local_steps):]
    matches = [
        package for package in offers
        if package["program"]["steps"] == missing_steps
    ]
    return matches if len(matches) == 1 else []


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _make_donor(path, archive_id, capability_name, key_field):
    with ExchangePopulation(path, archive_id=archive_id) as pop:
        root = pop.save(
            None,
            {"capabilities": {}, "experience": []},
            {"kind": "r09_root", "archive_id": archive_id},
        )
        pop.fork("specialist", root)
        learning = pop.learn("specialist", capability_name, _group_examples(key_field))
        pop.db.commit()
        hash_before_export = _sha256(path)
        package = pop.export_package("specialist", capability_name)
        hash_after_export_open = _sha256(path)
        integrity = pop.integrity()
        head = pop.head("specialist")
    hash_after_export_closed = _sha256(path)
    return {
        "root": root,
        "head": head,
        "artifact_id": learning["artifact"],
        "package": package,
        "integrity": integrity,
        "hash_before_export": hash_before_export,
        "hash_after_export_open": hash_after_export_open,
        "hash_after_export_closed": hash_after_export_closed,
    }


TASKS = [
    {"index": 0, "name": "status_by_region", "filter_field": "status", "filter_name": "filter_status", "group_field": "region", "group_name": "group_sum_region"},
    {"index": 1, "name": "status_by_category", "filter_field": "status", "filter_name": "filter_status", "group_field": "category", "group_name": "group_sum_category"},
    {"index": 2, "name": "category_by_region", "filter_field": "category", "filter_name": "filter_category", "group_field": "region", "group_name": "group_sum_region"},
    {"index": 3, "name": "category_by_category", "filter_field": "category", "filter_name": "filter_category", "group_field": "category", "group_name": "group_sum_category"},
]

POLICIES = ("isolation", "fixed_selective", "unrestricted", "random_one", "contract_matcher")


def run_experiment(archive_dir):
    archive_dir = Path(archive_dir)
    if archive_dir.exists() and any(archive_dir.iterdir()):
        raise ValueError("use a new empty archive directory to preserve previous runs")
    archive_dir.mkdir(parents=True, exist_ok=True)

    donor_specs = {
        "group_sum_region": ("r09-donor-region", "region"),
        "group_sum_category": ("r09-donor-category", "category"),
    }
    donors = {}
    donor_paths = {}
    for capability_name, (archive_id, key_field) in donor_specs.items():
        path = archive_dir / f"donor-{key_field}.sqlite"
        donor_paths[capability_name] = path
        donors[capability_name] = _make_donor(
            path, archive_id, capability_name, key_field
        )

    offers = [donors[name]["package"] for name in sorted(donors)]
    offer_by_digest = {package["package_digest"]: package for package in offers}
    offer_catalog = [
        {
            "capability_name": package["capability_name"],
            "artifact_id": package["artifact_id"],
            "program": package["artifact_body"]["program"],
            "package_digest": package["package_digest"],
            "payload_bytes": len(canonical(package).encode("utf-8")),
        }
        for package in offers
    ]
    offer_catalog_bytes = len(canonical(offer_catalog).encode("utf-8"))
    donor_hashes_before_export = {
        name: donors[name]["hash_before_export"] for name in donor_specs
    }
    donor_hashes_after_export_closed = {
        name: donors[name]["hash_after_export_closed"] for name in donor_specs
    }

    details = {policy: [] for policy in POLICIES}
    archive_integrity = []
    archive_hashes = {}
    for task in TASKS:
        goal_program = {
            "version": 1,
            "steps": [
                {"op": "filter_eq", "field": task["filter_field"], "value_param": "match_value"},
                {"op": "group_sum", "key_field": task["group_field"], "value_field": "amount"},
            ],
        }
        local_examples = _filter_examples(
            task["filter_field"],
            ("open", "pending", "closed") if task["filter_field"] == "status" else ("alpha", "beta", "gamma"),
            f"r09-{task['name']}",
        )
        fixed_selective_catalog = [
            offer for offer in offer_catalog
            if offer["capability_name"] == task["group_name"]
        ]
        for policy in POLICIES:
            archive_id = f"r09-{task['name']}-{policy}"
            db_name = f"recipient-{task['name']}-{policy}.sqlite"
            db_path = archive_dir / db_name
            with ExchangePopulation(db_path, archive_id=archive_id) as pop:
                root = pop.save(
                    None,
                    {"capabilities": {}, "experience": []},
                    {"kind": "r09_root", "archive_id": archive_id},
                )
                pop.fork("participant", root)
                local_learning = pop.learn(
                    "participant", task["filter_name"], local_examples
                )
                local_artifact_id = local_learning["artifact"]
                local_program = local_learning["program"]

                if policy == "isolation":
                    selected_catalog = []
                elif policy == "fixed_selective":
                    selected_catalog = list(fixed_selective_catalog)
                elif policy == "unrestricted":
                    selected_catalog = list(offer_catalog)
                elif policy == "random_one":
                    selected_catalog = [
                        random.Random(92017 + task["index"]).choice(offer_catalog)
                    ]
                elif policy == "contract_matcher":
                    selected_catalog = _contract_matcher(
                        goal_program, local_program, offer_catalog
                    )
                else:
                    raise ValueError(f"unknown acquisition policy: {policy}")
                selection_matches_fixed_selective = [
                    item["package_digest"] for item in selected_catalog
                ] == [
                    item["package_digest"] for item in fixed_selective_catalog
                ]
                selected = [
                    offer_by_digest[item["package_digest"]]
                    for item in selected_catalog
                ]
                # Selection is frozen before this deterministic holdout is generated.
                cases = _task_cases(task)

                imports = []
                adoptions = []
                for package in selected:
                    imported = pop.import_package(package)
                    imports.append(imported)
                    adoptions.append(
                        pop.adopt_imported("participant", imported["package_digest"])
                    )

                state = pop.get(pop.head("participant"))["state"]
                available = sorted(state["capabilities"])
                composition = None
                task_result = None
                if task["group_name"] in state["capabilities"]:
                    composition = pop.compose(
                        "participant", [task["filter_name"], task["group_name"]]
                    )
                    task_result = evaluate_program(composition["program"], cases)

                final_state = pop.get(pop.head("participant"))["state"]
                retained_id = final_state["capabilities"].get(task["filter_name"])
                retention_passed = 0
                if retained_id == local_artifact_id:
                    retained_program = pop.capability(retained_id)["program"]
                    for case in cases:
                        actual = execute_program(
                            retained_program, case["rows"], case["params"]
                        )
                        if canonical(actual) == canonical(case["expected_filter"]):
                            retention_passed += 1

                imported_names = [package["capability_name"] for package in selected]
                irrelevant = [name for name in imported_names if name != task["group_name"]]
                source_revision_ids = {
                    item["revision_id"]
                    for package in selected
                    for item in package["lineage"]
                }
                local_revision_ids = {
                    row[0] for row in pop.db.execute("SELECT id FROM revisions")
                }
                source_revisions_remain_external = not bool(
                    source_revision_ids & local_revision_ids
                )
                integrity = pop.integrity()
                archive_integrity.append({
                    "file": db_name,
                    "sqlite": integrity["sqlite"],
                    "foreign_key_errors": integrity["foreign_key_errors"],
                })
                details[policy].append({
                    "task": task["name"],
                    "archive_id": archive_id,
                    "archive_file": db_name,
                    "local_capability": task["filter_name"],
                    "local_artifact_id": local_artifact_id,
                    "local_capability_retained": retained_id == local_artifact_id,
                    "retention_cases_passed": retention_passed,
                    "retention_cases_total": len(cases),
                    "selected_offers": imported_names,
                    "selection_matches_fixed_selective": selection_matches_fixed_selective,
                    "irrelevant_offers_imported": irrelevant,
                    "package_bytes_received": sum(item["payload_bytes"] for item in imports),
                    "offer_catalog_bytes": offer_catalog_bytes,
                    "available_capabilities": available,
                    "composed": composition is not None,
                    "composition_artifact_id": composition["artifact"] if composition else None,
                    "task_passed": task_result["passed"] if task_result else 0,
                    "task_total": task_result["total"] if task_result else len(cases),
                    "task_accuracy": task_result["accuracy"] if task_result else 0.0,
                    "task_case_digest": digest(cases),
                    "selection_frozen_before_holdout": True,
                    "source_revisions_remain_external": source_revisions_remain_external,
                    "imported_lineage_references": pop.db.execute(
                        "SELECT COUNT(*) FROM imported_lineage"
                    ).fetchone()[0],
                    "recipient_revision_count": len(local_revision_ids),
                    "offer_catalog_bytes_received": (
                        0 if policy == "isolation" else offer_catalog_bytes
                    ),
                    "sqlite_integrity": integrity["sqlite"],
                    "foreign_key_errors": integrity["foreign_key_errors"],
                    "branch_head": pop.head("participant"),
                })
            archive_hashes[db_name] = _sha256(db_path)
        task_case_digests = {
            row["task_case_digest"]
            for policy in POLICIES
            for row in details[policy]
            if row["task"] == task["name"]
        }
        if len(task_case_digests) != 1:
            raise RuntimeError("policy conditions did not share identical held-out cases")

    donor_hashes_after_exchange = {
        name: _sha256(path) for name, path in donor_paths.items()
    }
    for name in donor_specs:
        archive_integrity.append({
            "file": donor_paths[name].name,
            "sqlite": donors[name]["integrity"]["sqlite"],
            "foreign_key_errors": donors[name]["integrity"]["foreign_key_errors"],
        })
        archive_hashes[donor_paths[name].name] = donor_hashes_after_exchange[name]

    summary = {}
    for policy, rows in details.items():
        total_passed = sum(row["task_passed"] for row in rows)
        total_cases = sum(row["task_total"] for row in rows)
        summary[policy] = {
            "participants": len(rows),
            "task_cases_passed": total_passed,
            "task_cases_total": total_cases,
            "task_accuracy": total_passed / total_cases,
            "participants_with_full_task_success": sum(
                row["task_accuracy"] == 1.0 for row in rows
            ),
            "retention_cases_passed": sum(row["retention_cases_passed"] for row in rows),
            "retention_cases_total": sum(row["retention_cases_total"] for row in rows),
            "local_capabilities_retained": all(
                row["local_capability_retained"] for row in rows
            ),
            "packages_imported": sum(len(row["selected_offers"]) for row in rows),
            "irrelevant_offers_imported": sum(
                len(row["irrelevant_offers_imported"]) for row in rows
            ),
            "package_bytes_received": sum(row["package_bytes_received"] for row in rows),
            "offer_catalog_bytes_received": sum(
                row["offer_catalog_bytes_received"] for row in rows
            ),
            "total_communication_bytes_received": sum(
                row["package_bytes_received"] + row["offer_catalog_bytes_received"]
                for row in rows
            ),
            "distinct_active_capability_sets": len({
                tuple(row["available_capabilities"]) for row in rows
            }),
            "all_source_revisions_remain_external": all(
                row["source_revisions_remain_external"] for row in rows
            ),
            "selections_matching_fixed_selective": sum(
                row["selection_matches_fixed_selective"] for row in rows
            ),
            "all_selections_match_fixed_selective": all(
                row["selection_matches_fixed_selective"] for row in rows
            ),
        }

    result = {
        "experiment": "r09_independent_capability_exchange_and_contract_matching",
        "protocol_version": 1,
        "backend": "deterministic_policy_comparison",
        "live_model_calls": 0,
        "task_profiles": [
            {
                "name": task["name"],
                "local_capability": task["filter_name"],
                "required_capability": task["group_name"],
                "irrelevant_offer": next(
                    name for name in donor_specs if name != task["group_name"]
                ),
                "heldout_cases": 12,
            }
            for task in TASKS
        ],
        "offer_catalog_bytes": offer_catalog_bytes,
        "donor_packages": {
            name: {
                "source_archive_id": donors[name]["package"]["source_archive_id"],
                "source_branch": donors[name]["package"]["source_branch"],
                "source_revision": donors[name]["package"]["source_revision"],
                "artifact_id": donors[name]["package"]["artifact_id"],
                "package_digest": donors[name]["package"]["package_digest"],
                "payload_bytes": len(canonical(donors[name]["package"]).encode("utf-8")),
                "lineage_references": len(donors[name]["package"]["lineage"]),
            }
            for name in donor_specs
        },
        "conditions": summary,
        "details": details,
        "archive_integrity": archive_integrity,
        "donor_archives_unchanged_by_export": {
            name: donor_hashes_before_export[name]
            == donor_hashes_after_export_closed[name]
            for name in donor_specs
        },
        "donor_archives_unchanged_during_exchange": {
            name: donor_hashes_after_export_closed[name] == donor_hashes_after_exchange[name]
            for name in donor_specs
        },
        "donor_archive_hashes": {
            name: {
                "before_export": donor_hashes_before_export[name],
                "after_export_open": donors[name]["hash_after_export_open"],
                "after_export_closed": donor_hashes_after_export_closed[name],
                "after_exchange": donor_hashes_after_exchange[name],
            }
            for name in donor_specs
        },
        "archive_sha256": archive_hashes,
        "limitations": [
            "Contract matching is a deterministic exact-step matcher, not a live model or autonomous goal generator.",
            "The experimenter-defined task contract exposes the required operation sequence to the matcher.",
            "Contract-matcher selections are compared explicitly with fixed selective transfer.",
            "Four related task profiles and twelve held-out cases per profile do not establish broad generalization.",
            "Packages carry a content hash and internally checked lineage references, but no digital signature or authenticated origin.",
            "Lineage revision bodies are checked in the source archive before export; the recipient preserves the compact revision-id and parent-id chain without importing donor revisions into its own history.",
            "The experiment uses local SQLite files and in-process package objects, not a network transport or concurrent processes.",
            "The bounded DSL and its operations remain experimenter-defined.",
        ],
    }
    if any(item["sqlite"] != "ok" or item["foreign_key_errors"] for item in archive_integrity):
        raise RuntimeError("one or more R09 archives failed integrity checks")
    if not all(result["donor_archives_unchanged_by_export"].values()):
        raise RuntimeError("export modified a donor archive")
    if not all(result["donor_archives_unchanged_during_exchange"].values()):
        raise RuntimeError("recipient exchange modified a donor archive")
    if not all(
        row["source_revisions_remain_external"]
        for rows in details.values() for row in rows
    ):
        raise RuntimeError("recipient history absorbed an external revision")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", required=True, help="New directory for independent SQLite archives")
    parser.add_argument("--json-out", required=True, help="Path for the experiment result JSON")
    args = parser.parse_args()
    output_path = Path(args.json_out)
    if output_path.exists():
        raise ValueError("refusing to overwrite an existing experiment result")
    result = run_experiment(args.archive_dir)
    rendered = json.dumps(result, indent=2, allow_nan=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("x", encoding="utf-8") as handle:
        handle.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
