"""A bounded executable-capability substrate for Continuum research."""

import argparse
import copy
import json
import math
from pathlib import Path

from continuum.inheritance import Population
from continuum.workbench import canonical, digest


DSL_VERSION = 1
MAX_ROWS = 256
MAX_EXAMPLES = 32
MAX_STEPS = 8
FIELDS = frozenset({"amount", "category", "id", "region", "status", "units"})
PARAMETERS = frozenset({"match_value"})


def _scalar(value):
    if value is None or isinstance(value, (str, bool, int)):
        return True
    return isinstance(value, float) and math.isfinite(value)


def _validate_rows(rows):
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError("rows must be a bounded list")
    schema = None
    for row in rows:
        if not isinstance(row, dict) or not row or not set(row).issubset(FIELDS):
            raise ValueError("invalid record fields")
        if schema is None:
            schema = set(row)
        elif set(row) != schema:
            raise ValueError("records must have a consistent schema")
        if not all(_scalar(value) for value in row.values()):
            raise ValueError("record values must be finite JSON scalars")
    return schema or set()


def validate_program(program):
    if not isinstance(program, dict) or set(program) != {"version", "steps"}:
        raise ValueError("program must contain only version and steps")
    if type(program["version"]) is not int or program["version"] != DSL_VERSION:
        raise ValueError("unsupported DSL version")
    steps = program["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError("invalid program length")
    grouped = False
    for index, step in enumerate(steps):
        if not isinstance(step, dict) or not isinstance(step.get("op"), str):
            raise ValueError("invalid operation")
        if step["op"] == "filter_eq":
            if set(step) != {"op", "field", "value_param"} or grouped:
                raise ValueError("invalid filter_eq operation or order")
            if (not isinstance(step["field"], str) or step["field"] not in FIELDS
                    or not isinstance(step["value_param"], str) or step["value_param"] not in PARAMETERS):
                raise ValueError("unsupported filter_eq field or parameter")
        elif step["op"] == "group_sum":
            if set(step) != {"op", "key_field", "value_field"} or grouped or index != len(steps) - 1:
                raise ValueError("group_sum must be the final operation")
            if (not isinstance(step["key_field"], str) or step["key_field"] not in FIELDS
                    or not isinstance(step["value_field"], str) or step["value_field"] not in FIELDS):
                raise ValueError("unsupported group_sum field")
            if step["key_field"] == step["value_field"]:
                raise ValueError("group and value fields must differ")
            grouped = True
        else:
            raise ValueError("unsupported operation")
    return program


def execute_program(program, rows, params=None):
    validate_program(program)
    _validate_rows(rows)
    params = {} if params is None else params
    if not isinstance(params, dict) or not set(params).issubset(PARAMETERS):
        raise ValueError("invalid execution parameters")
    if not all(_scalar(value) for value in params.values()):
        raise ValueError("execution parameters must be finite JSON scalars")

    current = list(rows)
    for step in program["steps"]:
        if step["op"] == "filter_eq":
            parameter = step["value_param"]
            if parameter not in params:
                raise ValueError(f"missing parameter {parameter}")
            field = step["field"]
            if current and field not in current[0]:
                raise ValueError(f"field {field} is absent from input")
            current = [row for row in current if row[field] == params[parameter]]
        else:
            key_field, value_field = step["key_field"], step["value_field"]
            totals = {}
            for row in current:
                if key_field not in row or value_field not in row:
                    raise ValueError("group_sum field is absent from input")
                value = row[value_field]
                if (isinstance(value, bool) or not isinstance(value, (int, float))
                        or (isinstance(value, float) and not math.isfinite(value))):
                    raise ValueError("group_sum requires finite numeric values")
                token = canonical(row[key_field])
                if token not in totals:
                    totals[token] = [row[key_field], 0]
                total = totals[token][1] + value
                if isinstance(total, float) and not math.isfinite(total):
                    raise ValueError("group_sum produced a non-finite total")
                totals[token][1] = total
            current = [
                {"key": totals[token][0], "total": totals[token][1]}
                for token in sorted(totals)
            ]
    return current


def _validate_examples(examples):
    if not isinstance(examples, list) or not 2 <= len(examples) <= MAX_EXAMPLES:
        raise ValueError("synthesis requires 2 to 32 examples")
    for example in examples:
        if not isinstance(example, dict) or set(example) != {"rows", "params", "expected"}:
            raise ValueError("invalid example fields")
        _validate_rows(example["rows"])
        if not isinstance(example["params"], dict) or not set(example["params"]).issubset(PARAMETERS):
            raise ValueError("invalid example parameters")
        if not all(_scalar(value) for value in example["params"].values()):
            raise ValueError("invalid example parameter value")
        if not isinstance(example["expected"], list):
            raise ValueError("expected output must be a list")
        canonical(example["expected"])


def synthesize(examples):
    """Find the unique one-operation program consistent with all demonstrations."""
    _validate_examples(examples)
    fields = set.intersection(*(_validate_rows(example["rows"]) for example in examples))
    candidates = []

    if all("match_value" in example["params"] for example in examples):
        for field in sorted(fields):
            program = {"version": DSL_VERSION, "steps": [
                {"op": "filter_eq", "field": field, "value_param": "match_value"}
            ]}
            if all(
                canonical(execute_program(program, item["rows"], item["params"])) == canonical(item["expected"])
                for item in examples
            ):
                candidates.append(program)

    for key_field in sorted(fields):
        for value_field in sorted(fields - {key_field}):
            program = {"version": DSL_VERSION, "steps": [
                {"op": "group_sum", "key_field": key_field, "value_field": value_field}
            ]}
            try:
                matches = all(
                    canonical(execute_program(program, item["rows"], item["params"])) == canonical(item["expected"])
                    for item in examples
                )
            except ValueError:
                matches = False
            if matches:
                candidates.append(program)

    unique = {canonical(candidate): candidate for candidate in candidates}
    if not unique:
        raise ValueError("no DSL program explains all examples")
    if len(unique) != 1:
        raise ValueError(f"ambiguous synthesis: {len(unique)} programs explain all examples")
    return next(iter(unique.values()))


def compose_programs(programs):
    if not isinstance(programs, list) or not programs:
        raise ValueError("at least one program is required")
    steps = []
    for program in programs:
        validate_program(program)
        steps.extend(copy.deepcopy(program["steps"]))
    return validate_program({"version": DSL_VERSION, "steps": steps})


class FunctionalPopulation(Population):
    """Persistent branches that learn, exchange and compose bounded DSL programs."""

    def __init__(self, path):
        super().__init__(path)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS capability_artifacts (id TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def fork(self, name, parent=None):
        if self.db.execute("SELECT 1 FROM branches WHERE name=?", (name,)).fetchone():
            raise ValueError("branch already exists")
        state = self.get(parent)["state"] if parent is not None else {"capabilities": {}, "experience": []}
        state = copy.deepcopy(state)
        state.setdefault("capabilities", {})
        state.setdefault("experience", [])
        revision = self.save(parent, state, {"kind": "functional_fork", "branch": name})
        with self.db:
            self.db.execute("INSERT INTO branches VALUES (?, ?)", (name, revision))
        return revision

    def _state(self, name):
        return copy.deepcopy(self.get(self.head(name))["state"])

    def _advance(self, name, parent, state, event):
        revision = self.save(parent, state, event)
        with self.db:
            changed = self.db.execute(
                "UPDATE branches SET head=? WHERE name=? AND head=?", (revision, name, parent)
            )
            if changed.rowcount != 1:
                raise ValueError("stale branch head")
        return revision

    def _store_capability(self, body):
        if not isinstance(body, dict) or "program" not in body:
            raise ValueError("invalid capability artifact")
        validate_program(body["program"])
        artifact_id = digest(body)
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO capability_artifacts VALUES (?, ?)",
                (artifact_id, canonical(body)),
            )
        self.capability(artifact_id)
        return artifact_id

    def capability(self, artifact_id):
        row = self.db.execute("SELECT body FROM capability_artifacts WHERE id=?", (artifact_id,)).fetchone()
        if row is None:
            raise KeyError(artifact_id)
        body = json.loads(row[0])
        if digest(body) != artifact_id:
            raise ValueError("capability artifact integrity failure")
        validate_program(body["program"])
        for revision_key in ("source_revision", "learned_at_revision"):
            if revision_key in body:
                self.get(body[revision_key])
        for component_id in body.get("components", {}).values():
            self.capability(component_id)
        return body

    def learn(self, name, capability_name, examples):
        head = self.head(name)
        experience = {
            "skill_name": capability_name,
            "digest": digest(examples),
            "examples": copy.deepcopy(examples),
            "source_branch": name,
            "source_revision": head,
        }
        return self._learn_from_record(name, capability_name, experience, record_experience=True)

    def learn_from_experience(self, name, capability_name, experience_digest):
        state = self._state(name)
        record = next((
            item for item in state["experience"]
            if item["skill_name"] == capability_name and item["digest"] == experience_digest
        ), None)
        if record is None:
            raise KeyError(experience_digest)
        return self._learn_from_record(name, capability_name, record, record_experience=False)

    def _learn_from_record(self, name, capability_name, record, record_experience):
        head = self.head(name)
        program = synthesize(record["examples"])
        body = {
            "kind": "synthesized_program_v1",
            "program": program,
            "training_digest": record["digest"],
            "source_branch": record["source_branch"],
            "source_revision": record["source_revision"],
            "learned_at_revision": head,
        }
        artifact_id = self._store_capability(body)
        state = self._state(name)
        if record_experience and not any(item["digest"] == record["digest"] for item in state["experience"]):
            state["experience"].append(copy.deepcopy(record))
        state["capabilities"][capability_name] = artifact_id
        revision = self._advance(name, head, state, {
            "kind": "capability_learned",
            "capability": capability_name,
            "artifact": artifact_id,
            "training_digest": record["digest"],
            "source_branch": record["source_branch"],
            "source_revision": record["source_revision"],
        })
        return {"revision": revision, "artifact": artifact_id, "program": program}

    def adopt(self, name, donor, capability_name):
        source_revision = self.head(donor)
        donor_state = self.get(source_revision)["state"]
        artifact_id = donor_state["capabilities"][capability_name]
        artifact = self.capability(artifact_id)
        parent = self.head(name)
        state = self._state(name)
        if capability_name in state["capabilities"]:
            raise ValueError("capability already exists on recipient")
        state["capabilities"][capability_name] = artifact_id
        revision = self._advance(name, parent, state, {
            "kind": "capability_adopted",
            "capability": capability_name,
            "artifact": artifact_id,
            "source_branch": donor,
            "source_revision": source_revision,
            "training_digest": artifact["training_digest"],
        })
        return {"revision": revision, "artifact": artifact_id,
                "payload_bytes": len(canonical(artifact).encode("utf-8"))}

    def exchange_all(self, name, donor):
        source_revision = self.head(donor)
        donor_state = self.get(source_revision)["state"]
        parent = self.head(name)
        state = self._state(name)
        incoming_capabilities = donor_state["capabilities"]
        for capability_name, artifact_id in incoming_capabilities.items():
            if capability_name in state["capabilities"] and state["capabilities"][capability_name] != artifact_id:
                raise ValueError(f"conflicting capability {capability_name}")
            self.capability(artifact_id)
            state["capabilities"][capability_name] = artifact_id
        known_experience = {item["digest"] for item in state["experience"]}
        incoming_experience = [
            copy.deepcopy(item) for item in donor_state["experience"]
            if item["digest"] not in known_experience
        ]
        state["experience"].extend(incoming_experience)
        payload = {
            "capabilities": {
                key: self.capability(value) for key, value in sorted(incoming_capabilities.items())
            },
            "experience": donor_state["experience"],
        }
        revision = self._advance(name, parent, state, {
            "kind": "unrestricted_exchange",
            "source_branch": donor,
            "source_revision": source_revision,
            "capabilities": sorted(incoming_capabilities),
            "experience_digests": sorted(item["digest"] for item in donor_state["experience"]),
            "payload_bytes": len(canonical(payload).encode("utf-8")),
        })
        return {"revision": revision, "capabilities": sorted(incoming_capabilities),
                "experience_count": len(incoming_experience),
                "payload_bytes": len(canonical(payload).encode("utf-8"))}

    def compose(self, name, capability_names, composed_name="composed"):
        if (not isinstance(capability_names, list) or len(capability_names) < 2
                or not all(isinstance(item, str) for item in capability_names)
                or len(set(capability_names)) != len(capability_names)):
            raise ValueError("composition requires at least two distinct capabilities")
        parent = self.head(name)
        state = self._state(name)
        components = {key: state["capabilities"][key] for key in capability_names}
        programs = [self.capability(artifact_id)["program"] for artifact_id in components.values()]
        program = compose_programs(programs)
        body = {
            "kind": "composed_program_v1",
            "program": program,
            "components": components,
            "source_branch": name,
            "source_revision": parent,
        }
        artifact_id = self._store_capability(body)
        state["capabilities"][composed_name] = artifact_id
        revision = self._advance(name, parent, state, {
            "kind": "capabilities_composed",
            "capability": composed_name,
            "artifact": artifact_id,
            "components": components,
        })
        return {"revision": revision, "artifact": artifact_id, "program": program}

    def execute(self, name, capability_name, rows, params=None):
        state = self._state(name)
        artifact_id = state["capabilities"][capability_name]
        return execute_program(self.capability(artifact_id)["program"], rows, params)

    def integrity(self):
        return {
            "sqlite": self.db.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_errors": self.db.execute("PRAGMA foreign_key_check").fetchall(),
        }


def _filter_examples(field, targets, prefix):
    examples = []
    for index, target in enumerate(targets):
        rows = []
        for offset in range(8):
            status = ("open", "closed", "pending")[(offset + index) % 3]
            category = ("alpha", "beta", "gamma")[(offset * 2 + index) % 3]
            row = {
                "id": f"{prefix}-{index}-{offset}",
                "status": status,
                "category": category,
                "region": ("north", "south", "east")[(offset + 2 * index) % 3],
                "amount": 3 + offset * 2 + index,
                "units": 1 + (offset * 3 + index) % 5,
            }
            rows.append(row)
        examples.append({
            "rows": rows,
            "params": {"match_value": target},
            "expected": [row for row in rows if row[field] == target],
        })
    return examples


def _group_examples():
    scenarios = [
        [("north", "alpha", 3, 1), ("south", "beta", 8, 4), ("north", "gamma", 6, 2),
         ("east", "alpha", 5, 3), ("south", "alpha", 2, 5), ("east", "beta", 9, 2)],
        [("west", "gamma", 11, 2), ("north", "beta", 4, 5), ("west", "alpha", 7, 1),
         ("south", "gamma", 13, 3), ("north", "alpha", 10, 2), ("south", "beta", 3, 4)],
        [("east", "beta", 12, 4), ("coast", "alpha", 5, 2), ("east", "gamma", 4, 1),
         ("coast", "gamma", 14, 5), ("ridge", "beta", 6, 3), ("ridge", "alpha", 9, 2)],
    ]
    examples = []
    for index, scenario in enumerate(scenarios):
        rows = [{"id": f"g-{index}-{offset}", "status": ("open", "closed")[offset % 2],
                 "region": region, "category": category, "amount": amount, "units": units}
                for offset, (region, category, amount, units) in enumerate(scenario)]
        totals = {}
        for row in rows:
            totals[row["region"]] = totals.get(row["region"], 0) + row["amount"]
        expected = [{"key": key, "total": totals[key]} for key in sorted(totals)]
        examples.append({"rows": rows, "params": {}, "expected": expected})
    return examples


def _reference_composite(rows, match_value):
    totals = {}
    for row in rows:
        if row["status"] == match_value:
            totals[row["region"]] = totals.get(row["region"], 0) + row["amount"]
    return [{"key": key, "total": totals[key]} for key in sorted(totals)]


def _heldout_cases(count=12):
    import random

    rng = random.Random(71017)
    cases = []
    statuses = ("ready", "queued", "review")
    regions = ("coast", "metro", "ridge")
    categories = ("alpha", "beta", "gamma")
    for index in range(count):
        target = statuses[index % len(statuses)]
        rows = []
        for offset in range(12):
            status = target if offset in (0, 3, 6, 9) else rng.choice(tuple(s for s in statuses if s != target))
            rows.append({
                "id": f"h-{index}-{offset}",
                "status": status,
                "region": rng.choice(regions),
                "category": rng.choice(categories),
                "amount": rng.randint(2, 23),
                "units": rng.randint(1, 7),
            })
        cases.append({
            "id": f"heldout-{index:02d}",
            "rows": rows,
            "params": {"match_value": target},
            "expected": _reference_composite(rows, target),
        })
    return cases


def evaluate_program(program, cases):
    results = []
    for case in cases:
        actual = execute_program(program, case["rows"], case["params"])
        results.append({"case": case["id"], "passed": canonical(actual) == canonical(case["expected"])})
    passed = sum(item["passed"] for item in results)
    return {"passed": passed, "total": len(results), "accuracy": passed / len(results), "cases": results}


def run_experiment(path, heldout_count=12):
    path = Path(path)
    if path.exists():
        raise ValueError("use a new database to preserve previous runs")
    filter_examples = _filter_examples("status", ("open", "pending", "closed"), "status")
    category_examples = _filter_examples("category", ("alpha", "beta", "gamma"), "category")
    group_examples = _group_examples()
    heldout = _heldout_cases(heldout_count)

    with FunctionalPopulation(path) as pop:
        root = pop.save(None, {"capabilities": {}, "experience": []}, {"kind": "root"})
        pop.fork("status-specialist", root)
        status_learning = pop.learn("status-specialist", "filter_status", filter_examples)
        pop.fork("aggregation-specialist", root)
        group_learning = pop.learn("aggregation-specialist", "group_sum_region", group_examples)
        category_learning = pop.learn("aggregation-specialist", "filter_category", category_examples)

        status_head = pop.head("status-specialist")
        pop.fork("isolated", status_head)
        pop.fork("selective-transfer", status_head)
        pop.fork("unrestricted-exchange", status_head)

        selective_transfer = pop.adopt("selective-transfer", "aggregation-specialist", "group_sum_region")
        unrestricted_exchange = pop.exchange_all("unrestricted-exchange", "aggregation-specialist")

        selective_composition = pop.compose(
            "selective-transfer", ["filter_status", "group_sum_region"]
        )
        unrestricted_composition = pop.compose(
            "unrestricted-exchange", ["filter_status", "group_sum_region"]
        )
        selective_result = evaluate_program(selective_composition["program"], heldout)
        unrestricted_result = evaluate_program(unrestricted_composition["program"], heldout)

        isolated_state = pop.get(pop.head("isolated"))["state"]
        isolated = {
            "capabilities": sorted(isolated_state["capabilities"]),
            "composed": False,
            "reason": "group_sum_region was not available in the isolated branch",
            "composite_accuracy": None,
        }
        single_capability_baselines = {
            "filter_only": evaluate_program(
                pop.capability(isolated_state["capabilities"]["filter_status"])["program"], heldout
            ),
            "group_sum_only": evaluate_program(
                pop.capability(pop.get(pop.head("aggregation-specialist"))["state"]["capabilities"]["group_sum_region"])["program"],
                heldout,
            ),
        }

        selective_state = pop.get(pop.head("selective-transfer"))["state"]
        unrestricted_state = pop.get(pop.head("unrestricted-exchange"))["state"]
        integrity = pop.integrity()
        result = {
            "experiment": "functional_capability_transfer_and_composition",
            "protocol_version": 1,
            "backend": "bounded_enumerative_program_synthesis",
            "live_model_calls": 0,
            "root_revision": root,
            "training": {
                "filter_status_examples": len(filter_examples),
                "group_sum_examples": len(group_examples),
                "filter_category_examples": len(category_examples),
                "heldout_cases": len(heldout),
                "digests": {
                    "filter_status": digest(filter_examples),
                    "group_sum_region": digest(group_examples),
                    "filter_category": digest(category_examples),
                    "heldout": digest(heldout),
                },
            },
            "learned_programs": {
                "filter_status": status_learning["program"],
                "group_sum_region": group_learning["program"],
                "filter_category": category_learning["program"],
            },
            "single_capability_baselines": single_capability_baselines,
            "conditions": {
                "isolated": isolated,
                "selective_transfer": {
                    "capabilities": sorted(selective_state["capabilities"]),
                    "transferred_capability": "group_sum_region",
                    "payload_bytes": selective_transfer["payload_bytes"],
                    "composed": True,
                    "program": selective_composition["program"],
                    "composite_accuracy": selective_result,
                },
                "unrestricted_exchange": {
                    "capabilities": sorted(unrestricted_state["capabilities"]),
                    "transferred_capabilities": unrestricted_exchange["capabilities"],
                    "transferred_experiences": unrestricted_exchange["experience_count"],
                    "payload_bytes": unrestricted_exchange["payload_bytes"],
                    "composed": True,
                    "program": unrestricted_composition["program"],
                    "composite_accuracy": unrestricted_result,
                },
            },
            "lineage": {
                "status_specialist_head": status_head,
                "aggregation_specialist_head": pop.head("aggregation-specialist"),
                "isolated_head": pop.head("isolated"),
                "selective_head": pop.head("selective-transfer"),
                "unrestricted_head": pop.head("unrestricted-exchange"),
            },
            "integrity": integrity,
        }
        if integrity["sqlite"] != "ok" or integrity["foreign_key_errors"]:
            raise RuntimeError("archive integrity check failed")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="New SQLite archive for this experiment")
    parser.add_argument("--json-out", help="Optional path for the JSON result")
    parser.add_argument("--heldout", type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.heldout <= 64:
        parser.error("--heldout must be between 1 and 64")
    result = run_experiment(args.db, args.heldout)
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
