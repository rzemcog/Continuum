"""Bounded R03 experiment: persistent branches and selective module inheritance."""
import argparse
import json

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression

from continuum.workbench import Archive, DEV, LABELS, TEST, TRAIN, canonical, digest, evaluate, train_router, vectorizer


ROLES = ("calculate", "search")
POLICIES = ("selective", "always", "never")


def learn_specialist(role, origin, corrupt_labels=False):
    if role not in ROLES:
        raise ValueError("unsupported specialist role")
    examples = TRAIN[role] + TRAIN["recall"]
    labels = [1] * len(TRAIN[role]) + [0] * len(TRAIN["recall"])
    if corrupt_labels:
        labels = [1 - label for label in labels]
    model = LogisticRegression(max_iter=200, random_state=0).fit(vectorizer().transform(examples), labels)
    return {
        "kind": "hashed_binary_v1", "role": role, "origin": origin,
        "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0]),
        "training_digest": digest(list(zip(examples, labels))),
        "sklearn": sklearn.__version__, "corrupt_labels": corrupt_labels,
    }


def specialist_parameters(artifact):
    if artifact["kind"] != "hashed_binary_v1" or artifact["role"] not in ROLES:
        raise ValueError("unsupported specialist")
    coef = np.asarray(artifact["coef"], dtype=float)
    bias = float(artifact["intercept"])
    if coef.shape != (512,) or not np.isfinite(coef).all() or not np.isfinite(bias):
        raise ValueError("invalid specialist parameters")
    return coef, bias


class Population(Archive):
    """Experiment-specific persistent branches; immutable artifacts are shared by reference."""

    def __init__(self, path):
        super().__init__(path)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS branches (name TEXT PRIMARY KEY, head TEXT NOT NULL REFERENCES revisions(id))")

    def store_artifact(self, body):
        self.get(body["origin"])
        specialist_parameters(body)
        artifact_id = digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO artifacts VALUES (?, ?)", (artifact_id, canonical(body)))
        self.artifact(artifact_id)
        return artifact_id

    def artifact(self, artifact_id):
        row = self.db.execute("SELECT body FROM artifacts WHERE id=?", (artifact_id,)).fetchone()
        if row is None:
            raise KeyError(artifact_id)
        body = json.loads(row[0])
        if digest(body) != artifact_id:
            raise ValueError("artifact integrity failure")
        specialist_parameters(body)
        return body

    def fork(self, name, parent=None):
        if self.db.execute("SELECT 1 FROM branches WHERE name=?", (name,)).fetchone():
            raise ValueError("branch already exists")
        state = self.get(parent)["state"] if parent is not None else {"modules": {}}
        revision = self.save(parent, state, {"kind": "fork", "branch": name})
        with self.db:
            self.db.execute("INSERT INTO branches VALUES (?, ?)", (name, revision))
        return revision

    def head(self, name):
        row = self.db.execute("SELECT head FROM branches WHERE name=?", (name,)).fetchone()
        if row is None:
            raise KeyError(name)
        self.get(row[0])
        return row[0]

    def predictor(self, state):
        modules = []
        for role, artifact_id in sorted(state["modules"].items()):
            artifact = self.artifact(artifact_id)
            if artifact["role"] != role:
                raise ValueError("specialist role mismatch")
            modules.append((role, *specialist_parameters(artifact)))

        def predict(text):
            features = vectorizer().transform([text])
            candidates = [(float((features @ coef)[0] + bias), role) for role, coef, bias in modules]
            margin, role = max(candidates, default=(0.0, "recall"))
            return role if margin > 0 else "recall"

        return predict

    def scores(self, state, dataset):
        predict = self.predictor(state)
        return {label: sum(predict(text) == label for text in dataset[label]) / len(dataset[label]) for label in LABELS}

    def transition(self, name, parent, role, artifact_id, action, policy, source=None):
        if role not in ROLES or policy not in POLICIES:
            raise ValueError("unsupported role or policy")
        if self.head(name) != parent:
            raise ValueError("stale branch head")
        if action == "adopt":
            if source is None or self.get(source)["state"]["modules"].get(role) != artifact_id or artifact_id is None:
                raise ValueError("artifact is not attached to source revision")
        elif action == "learn":
            if source is not None or artifact_id is None or self.artifact(artifact_id)["origin"] != parent:
                raise ValueError("artifact was not learned from current revision")
        elif action != "remove" or artifact_id is not None or source is not None:
            raise ValueError("invalid action")

        original = self.get(parent)["state"]
        modules = dict(original["modules"])
        if artifact_id is None:
            modules.pop(role, None)
        else:
            if self.artifact(artifact_id)["role"] != role:
                raise ValueError("specialist role mismatch")
            modules[role] = artifact_id
        candidate = {"modules": modules}
        before, after = self.scores(original, DEV), self.scores(candidate, DEV)
        improves = all(after[k] >= before[k] for k in LABELS) and sum(after.values()) > sum(before.values())
        accepted = policy == "always" or (policy == "selective" and improves)
        event = {"branch": name, "kind": action, "role": role, "artifact": artifact_id,
                 "source": source, "policy": policy, "before": before, "after": after, "accepted": accepted}
        revision = self.save(parent, candidate, event)
        if accepted:
            with self.db:
                changed = self.db.execute("UPDATE branches SET head=? WHERE name=? AND head=?", (revision, name, parent))
                if changed.rowcount != 1:
                    raise ValueError("stale branch head")
        return {"candidate": revision, "active": self.head(name), **event}

    def learn(self, name, role, corrupt_labels=False):
        parent = self.head(name)
        artifact_id = self.store_artifact(learn_specialist(role, parent, corrupt_labels))
        return self.transition(name, parent, role, artifact_id, "learn", "always")

    def adopt(self, name, role, source, policy):
        artifact_id = self.get(source)["state"]["modules"][role]
        return self.transition(name, self.head(name), role, artifact_id, "adopt", policy, source)

    def remove(self, name, role, policy):
        return self.transition(name, self.head(name), role, None, "remove", policy)


def experiment(path):
    with Population(path) as pop:
        ancestor = pop.fork("ancestor")
        pop.fork("recipient", ancestor)
        recipient = pop.learn("recipient", "calculate")["active"]
        pop.fork("donor-good", ancestor)
        good = pop.learn("donor-good", "search")["active"]
        pop.fork("donor-corrupt", ancestor)
        corrupt = pop.learn("donor-corrupt", "search", corrupt_labels=True)["active"]
        orders = {"good-first": (good, corrupt), "corrupt-first": (corrupt, good)}
        for order in orders:
            for policy in POLICIES:
                pop.fork(f"{order}/{policy}", recipient)

    # Reopen the archive before recipient-side adoption. Both donor artifacts remain immutable.
    results = {}
    with Population(path) as pop:
        for order, donors in orders.items():
            for policy in POLICIES:
                name = f"{order}/{policy}"
                events = [pop.adopt(name, "search", donor, policy) for donor in donors]
                active = pop.head(name)
                state = pop.get(active)["state"]
                results[name] = {"events": events, "active": active, "modules": state["modules"], "test": pop.scores(state, TEST)}
        baseline = pop.scores(pop.get(recipient)["state"], TEST)
        donors = {name: {"revision": rev, "modules": pop.get(rev)["state"]["modules"],
                         "test": pop.scores(pop.get(rev)["state"], TEST)} for name, rev in (("good", good), ("corrupt", corrupt))}
    return {"backend": "fixed experimental policies", "ancestor": ancestor, "recipient": recipient,
            "recipient_test": baseline, "donors": donors, "conditions": results,
            "centralized_joint_test": evaluate({"router": train_router()}, TEST)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="New experiment database; branch names must not already exist")
    args = parser.parse_args()
    print(json.dumps(experiment(args.db), indent=2))


if __name__ == "__main__":
    main()
