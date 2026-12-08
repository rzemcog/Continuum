"""Bounded capability acquisition; a prototype, not a general agent runtime."""
import argparse
import hashlib
import json
import os
import sqlite3
import urllib.request

import numpy as np
import sklearn
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import LogisticRegression

LABELS = ("calculate", "recall", "search")
TRAIN = {
    "calculate": ["calculate the sum", "compute the average", "multiply these numbers", "solve the equation", "calculate the percentage", "compute the total", "calculate the difference", "divide the values"],
    "recall": ["recall our previous decision", "retrieve my memory", "remember my preference", "recall the earlier plan", "retrieve our conversation", "remember the project", "recall my earlier request", "retrieve the stored notes"],
    "search": ["search the web", "find current news", "look up the latest release", "search online documentation", "find public sources", "look up today's price", "search recent research", "find the official website"],
}
DEV = {"calculate": ["compute the sum", "calculate the average"], "recall": ["recall my preference", "retrieve the previous plan"], "search": ["search current news", "look up official sources"]}
TEST = {"calculate": ["calculate the monthly total", "compute the difference in cost", "multiply the two values"], "recall": ["recall our project requirements", "retrieve the stored decision", "remember my earlier preference"], "search": ["search online for the new version", "find recent public research", "look up the current release"]}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Archive:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE IF NOT EXISTS revisions (id TEXT PRIMARY KEY, parent TEXT REFERENCES revisions(id), body TEXT NOT NULL)")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    def get(self, revision):
        row = self.db.execute("SELECT body FROM revisions WHERE id=?", (revision,)).fetchone()
        if row is None:
            raise KeyError(revision)
        body = json.loads(row[0])
        if digest(body) != revision:
            raise ValueError("revision integrity failure")
        return body

    def save(self, parent, state, event):
        if parent is not None:
            self.get(parent)
        body = {"parent": parent, "state": state, "event": event}
        revision = digest(body)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO revisions VALUES (?, ?, ?)", (revision, parent, canonical(body)))
        return revision


def vectorizer():
    return HashingVectorizer(n_features=512, alternate_sign=False, ngram_range=(1, 2))


def pairs(dataset):
    return [(text, label) for label in LABELS for text in dataset[label]]


def train_router():
    rows = pairs(TRAIN)
    model = LogisticRegression(max_iter=200, random_state=0).fit(vectorizer().transform([x for x, _ in rows]), [y for _, y in rows])
    return {"kind": "hashed_logistic_v1", "classes": model.classes_.tolist(), "coef": model.coef_.tolist(), "intercept": model.intercept_.tolist(), "training_digest": digest(TRAIN), "sklearn": sklearn.__version__}


def predict(state, text):
    router = state.get("router")
    if router is None:
        return "recall"
    if router["kind"] != "hashed_logistic_v1" or router["classes"] != list(LABELS):
        raise ValueError("unsupported router")
    coef, bias = np.asarray(router["coef"]), np.asarray(router["intercept"])
    if coef.shape != (3, 512) or bias.shape != (3,) or not np.isfinite(coef).all() or not np.isfinite(bias).all():
        raise ValueError("invalid router parameters")
    scores = vectorizer().transform([text]) @ coef.T + bias
    return router["classes"][int(np.argmax(scores[0]))]


def evaluate(state, dataset):
    return {label: sum(predict(state, x) == label for x in dataset[label]) / len(dataset[label]) for label in LABELS}


def observation(state):
    return {"development_scores": evaluate(state, DEV), "available_actions": ["keep", "learn_router"], "training_examples": len(pairs(TRAIN)), "objective": "Improve route selection without reducing any development class score."}


def model_decision(obs, endpoint, model):
    # Endpoint and credentials are operator supplied, never chosen by the model.
    request = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", data=canonical({"model": model, "messages": [{"role": "system", "content": "Select one available action. Return only JSON with keys action and reason. learn_router trains and attaches a text classifier from the provided labeled experience."}, {"role": "user", "content": canonical(obs)}], "temperature": 0}).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("CONTINUUM_API_KEY", "local")})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(json.load(response)["choices"][0]["message"]["content"])


def step(archive, parent, decide):
    original = archive.get(parent)["state"]
    obs = observation(original)
    choice = decide(obs)
    if not isinstance(choice, dict) or set(choice) != {"action", "reason"} or choice["action"] not in obs["available_actions"] or not isinstance(choice["reason"], str) or len(choice["reason"]) > 2000:
        raise ValueError("invalid proposal")
    candidate = dict(original)
    if choice["action"] == "learn_router":
        candidate["router"] = train_router()
    before, after = obs["development_scores"], evaluate(candidate, DEV)
    accepted = all(after[k] >= before[k] for k in LABELS) and sum(after.values()) > sum(before.values())
    revision = archive.save(parent, candidate, {"proposal": choice, "before": before, "after": after, "accepted": accepted})
    return revision, revision if accepted else parent


def demo(path, decide):
    with Archive(path) as archive:
        root = archive.save(None, {}, {"kind": "root"})
        candidate, active = step(archive, root, decide)
    with Archive(path) as archive:
        return {"root": root, "candidate": candidate, "active": active, "event": archive.get(candidate)["event"], "test_before": evaluate(archive.get(root)["state"], TEST), "test_after": evaluate(archive.get(active)["state"], TEST)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--endpoint", help="Operator-selected OpenAI-compatible base URL, ending in /v1")
    parser.add_argument("--model")
    args = parser.parse_args()
    if bool(args.endpoint) != bool(args.model):
        parser.error("--endpoint and --model must be supplied together")
    if args.endpoint:
        decide = lambda obs: model_decision(obs, args.endpoint, args.model)
    else:
        # Explicit test double, not an autonomous agent.
        decide = lambda obs: {"action": "learn_router", "reason": "scripted fixture"}
    print(json.dumps({"decision_backend": "model" if args.endpoint else "fixture", **demo(args.db, decide)}, indent=2))


if __name__ == "__main__":
    main()
