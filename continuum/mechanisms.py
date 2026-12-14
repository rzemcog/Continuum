"""R07 pilot: bounded, versioned rules for recipient-side inheritance."""
import argparse
import json
import math
import random
from pathlib import Path

import sklearn
from sklearn.linear_model import LogisticRegression

from continuum.inheritance import Population, ROLES
from continuum.workbench import DEV, LABELS, TEST, TRAIN, digest, vectorizer


# Calibration and confirmation use different scenario seeds and evaluation phrases.
# Neither evaluation set is available to the policy while selecting a donor.
CALIBRATION = TEST
CONFIRMATION = {
    "calculate": ["compute the remaining balance", "divide the monthly expenses", "multiply the quantities", "calculate the final amount", "solve this arithmetic problem", "compute the median"],
    "recall": ["remember our agreed deadline", "retrieve my old conversation", "recall the earlier instruction", "retrieve the saved preference", "remember my previous answer", "recall our last meeting"],
    "search": ["find the latest published paper", "search for current market information", "look up the new documentation", "find official public records", "search online for recent reports", "look up the current version"],
}
FEATURES = ("target", "retained", "recall")
SELECTIVE = {"weights": {k: 1 for k in FEATURES}, "floors": {k: 0 for k in FEATURES}}
TARGET_ONLY = {"weights": {"target": 1, "retained": 0, "recall": 0}, "floors": {k: -1 for k in FEATURES}}


def validate_rule(rule):
    if not isinstance(rule, dict) or set(rule) != {"weights", "floors"}:
        raise ValueError("expected weights and floors")
    for field, low, high in (("weights", 0, 4), ("floors", -1, 0)):
        values = rule[field]
        if not isinstance(values, dict) or set(values) != set(FEATURES):
            raise ValueError("invalid rule features")
        for value in values.values():
            if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError("invalid rule coefficient")
    if not any(rule["weights"].values()):
        raise ValueError("all weights are zero")
    return rule


def choose(options, rule):
    """Keep on ties; otherwise use the first highest-scoring eligible donor."""
    validate_rule(rule)
    best, best_score = 0, 0
    for index, option in enumerate(options[1:], 1):
        delta = option["delta"]
        if any(delta[k] < rule["floors"][k] for k in FEATURES):
            continue
        score = sum(rule["weights"][k] * delta[k] for k in FEATURES)
        if score > best_score:
            best, best_score = index, score
    return best


def variant(pop, name, ancestor, role, rng, profile):
    origin = pop.fork(name, ancestor)
    other = next(r for r in ROLES if r != role)
    examples = TRAIN[role] + TRAIN["recall"] + rng.sample(TRAIN[other], profile[0])
    labels = [1] * len(TRAIN[role]) + [0] * (len(examples) - len(TRAIN[role]))
    for i in rng.sample(range(len(labels)), profile[1]):
        labels[i] = 1 - labels[i]
    model = LogisticRegression(max_iter=200, random_state=0).fit(vectorizer().transform(examples), labels)
    body = {"kind": "hashed_binary_v1", "role": role, "origin": origin,
            "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0]),
            "training_digest": digest(list(zip(examples, labels))), "sklearn": sklearn.__version__,
            "training_examples": list(zip(examples, labels)), "profile": list(profile)}
    artifact = pop.store_artifact(body)
    return pop.transition(name, origin, role, artifact, "learn", "always")["active"]


def scenario(pop, seed):
    rng = random.Random(seed)
    prefix = f"s{seed}"
    target = ROLES[seed % 2]
    retained = next(r for r in ROLES if r != target)
    root = pop.fork(prefix + "/ancestor")
    recipient = prefix + "/recipient"
    pop.fork(recipient, root)
    parent = pop.learn(recipient, retained)["active"]
    original = pop.get(parent)["state"]
    before = pop.scores(original, DEV)
    roles = {"target": target, "retained": retained, "recall": "recall"}
    options = [{"revision": parent, "delta": dict.fromkeys(FEATURES, 0)}]
    # Counterbalance positions; profiles vary contamination and other-role negatives.
    profiles = [(rng.randrange(9), rng.randrange(3)), (rng.randrange(9), rng.randrange(2, 6)),
                (rng.randrange(9), rng.randrange(4, 9))]
    rng.shuffle(profiles)
    for i, profile in enumerate(profiles):
        source = variant(pop, f"{prefix}/donor-{i}", root, target, rng, profile)
        branch = f"{prefix}/candidate-{i}"
        pop.fork(branch, parent)
        event = pop.adopt(branch, target, source, "always")
        options.append({"revision": event["active"], "delta": {k: event["after"][v] - before[v] for k, v in roles.items()}})
    return {"seed": seed, "target": target, "options": options}


def evaluate_scenario(pop, case, rules, dataset):
    options = case["options"]
    choices = {name: choose(options, rule) for name, rule in rules.items()}
    choices.update(keep=0, random=random.Random(case["seed"] + 100000).randrange(len(options)))
    # All policies choose using the same options before evaluation labels are used.
    outcomes = [pop.scores(pop.get(option["revision"])["state"], dataset) for option in options]
    return {**case, "choices": choices, "outcomes": outcomes}


def summarize(rows):
    result = {}
    for name in rows[0]["choices"]:
        selected = [row["outcomes"][row["choices"][name]] for row in rows]
        means = {label: sum(s[label] for s in selected) / len(rows) for label in LABELS}
        retained = [next(r for r in ROLES if r != row["target"]) for row in rows]
        result[name] = {"class_means": means, "macro_mean": sum(means.values()) / len(LABELS),
                        "target_mean": sum(s[row["target"]] for s, row in zip(selected, rows)) / len(rows),
                        "retained_mean": sum(s[r] for s, r in zip(selected, retained)) / len(rows),
                        "adoptions": sum(row["choices"][name] != 0 for row in rows)}
    return result


def experiment(path, candidate=None, calibration_count=12, confirmation_count=48):
    if candidate is not None:
        validate_rule(candidate)
    if not 1 <= calibration_count <= 64 or not 1 <= confirmation_count <= 64:
        raise ValueError("invalid scenario count")
    if Path(path).exists():
        raise ValueError("use a new database to preserve previous runs")
    rules = {"selective": SELECTIVE, "target_only": TARGET_ONLY}
    if candidate is not None:
        rules["candidate"] = candidate
    with Population(path) as pop:
        rule_versions = {name: pop.save(None, {"rule": rule}, {"kind": "development_rule", "name": name}) for name, rule in rules.items()}
        calibration = [evaluate_scenario(pop, scenario(pop, seed), rules, CALIBRATION) for seed in range(calibration_count)]
        confirmation = [evaluate_scenario(pop, scenario(pop, seed), rules, CONFIRMATION) for seed in range(1000, 1000 + confirmation_count)]
    return {"rules": rules, "rule_versions": rule_versions,
            "candidate_origin": "operator-supplied JSON" if candidate is not None else None,
            "datasets": {"development": digest(DEV), "calibration": digest(CALIBRATION), "confirmation": digest(CONFIRMATION)},
            "calibration": calibration, "confirmation": confirmation,
            "calibration_summary": summarize(calibration), "confirmation_summary": summarize(confirmation)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--candidate", type=Path, help="Optional JSON rule, frozen before confirmation")
    args = parser.parse_args()
    candidate = json.loads(args.candidate.read_text(encoding="utf-8")) if args.candidate else None
    print(json.dumps(experiment(args.db, candidate), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
