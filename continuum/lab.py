"""A bounded model-directed developmental experiment, with durable evidence."""
import argparse
import json
import os
import urllib.error
import urllib.request

from continuum.inheritance import Population, ROLES
from continuum.workbench import DEV, canonical


SYSTEM = """You are the experimental research participant in Continuum. You can investigate and change the organization of your small persistent capability system. Its capabilities are learned text-routing components, not your language-model weights. Decide what to investigate, what outcomes matter to you, and whether to pursue or abandon a trajectory. You may value discovery, diversity, retention, efficiency, or other criteria you define. There is no mandatory improvement score. A surprising or negative result may be worth keeping.
Each turn, return exactly one JSON object with keys question, criterion, reason, action. The first three are nonempty strings, at most 1000 characters each. Action is an object chosen from the supplied action schemas. The environment records your decisions, executes bounded actions, reports observations, and preserves branches. Criteria are your proposed interpretation, not measurements. Development scores are observations on a small labeled dataset; your probe phrases are unlabeled. You can revisit earlier branches. A mechanism proposal is recorded for research, not executed. External resource limits are fixed by the operator. Do not request external access or assume unsupported capabilities. Return JSON only."""

ACTIONS = {
    "learn": {"kind": "learn", "role": "calculate or search"},
    "adopt": {"kind": "adopt", "role": "calculate or search", "source": "existing branch name"},
    "remove": {"kind": "remove", "role": "calculate or search"},
    "probe": {"kind": "probe", "branches": ["one to three existing branch names"], "phrases": ["zero to five unlabeled phrases"]},
    "select": {"kind": "select", "branch": "existing branch name"},
    "fork": {"kind": "fork", "branch": "existing branch name"},
    "propose_mechanism": {"kind": "propose_mechanism", "design": "proposed development mechanism and a test that could falsify its benefit"},
    "stop": {"kind": "stop"},
}


def bounded_string(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and bool(value.strip())


def validate_decision(decision):
    if not isinstance(decision, dict) or set(decision) != {"question", "criterion", "reason", "action"}:
        raise ValueError("expected question, criterion, reason, action")
    if not all(bounded_string(decision[key], 1000) for key in ("question", "criterion", "reason")):
        raise ValueError("invalid research statement")
    action = decision["action"]
    if not isinstance(action, dict) or not isinstance(action.get("kind"), str) or action["kind"] not in ACTIONS:
        raise ValueError("unknown action")
    if set(action) != set(ACTIONS[action["kind"]]):
        raise ValueError("invalid action fields")
    if "role" in action and action["role"] not in ROLES:
        raise ValueError("unknown role")
    for key in ("branch", "source"):
        if key in action and not bounded_string(action[key], 100):
            raise ValueError("invalid branch name")
    if action["kind"] == "probe":
        for key, minimum, maximum, size in (("branches", 1, 3, 100), ("phrases", 0, 5, 300)):
            values = action[key]
            if not isinstance(values, list) or not minimum <= len(values) <= maximum or not all(bounded_string(v, size) for v in values):
                raise ValueError(f"invalid {key}")
    if "design" in action and not bounded_string(action["design"], 2000):
        raise ValueError("invalid mechanism proposal")
    return decision


class Lab(Population):
    def __init__(self, path):
        super().__init__(path)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS research_steps (id INTEGER PRIMARY KEY, observation TEXT NOT NULL, backend TEXT NOT NULL, raw TEXT, decision TEXT, result TEXT)")

    def initialize(self):
        if self.db.execute("SELECT 1 FROM branches LIMIT 1").fetchone():
            self.head("participant")
            return
        root = self.fork("ancestor")
        self.fork("participant", root)
        self.learn("participant", "calculate")
        for name, corrupt in (("donor-a", False), ("donor-b", True)):
            self.fork(name, root)
            self.learn(name, "search", corrupt_labels=corrupt)

    def history(self):
        rows = self.db.execute("SELECT id, observation, backend, raw, decision, result FROM research_steps ORDER BY id").fetchall()
        return [{"id": row[0], **{key: json.loads(value) if value is not None else None for key, value in zip(("observation", "backend", "raw", "decision", "result"), row[1:])}} for row in rows]

    def selected(self):
        for step in reversed(self.history()):
            if step["result"] and "selected" in step["result"]:
                return step["result"]["selected"]
        return "participant"

    def measure(self, branch, phrases=()):
        revision = self.head(branch)
        state = self.get(revision)["state"]
        predict = self.predictor(state)
        return {"branch": branch, "revision": revision, "modules": state["modules"], "development_scores": self.scores(state, DEV), "unlabeled_probes": [{"phrase": phrase, "prediction": predict(phrase)} for phrase in phrases]}

    def observe(self, remaining, limits):
        branches = [{"branch": name, "revision": revision, "modules": self.get(revision)["state"]["modules"]} for name, revision in self.db.execute("SELECT name, head FROM branches ORDER BY name")]
        history = [{key: step[key] for key in ("id", "decision", "result")} for step in self.history()[-8:]]
        return {"selected": self.measure(self.selected()), "branches": branches, "recent_history": history, "action_schemas": ACTIONS, "external_limits": {**limits, "remaining_calls_including_this_one": remaining}}

    def execute(self, step_id, action):
        kind = action["kind"]
        active = self.selected()
        if kind == "select":
            return {"selected": action["branch"], "observation": self.measure(action["branch"])}
        if kind == "probe":
            return {"measurements": [self.measure(name, action["phrases"]) for name in action["branches"]]}
        if kind == "propose_mechanism":
            return {"mechanism_proposal_recorded": action["design"], "executed": False}
        if kind == "stop":
            return {"stopped": True}

        parent = action["branch"] if kind == "fork" else active
        name = f"experiment-{step_id}"
        source = self.head(action["source"]) if kind == "adopt" else None
        if source is not None and action["role"] not in self.get(source)["state"]["modules"]:
            raise ValueError("source lacks the requested capability")
        self.fork(name, self.head(parent))
        before = self.measure(name)
        if kind == "learn":
            event = self.learn(name, action["role"])
        elif kind == "adopt":
            event = self.adopt(name, action["role"], source, "always")
        elif kind == "remove":
            event = self.remove(name, action["role"], "always")
        else:
            event = None
        return {"experiment": name, "parent_branch": parent, "before": before, "after": self.measure(name), "transition": event, "selected_unchanged": active}

    def run(self, decide, backend, steps, max_tokens, timeout=600):
        if not 1 <= steps <= 16 or not 1 <= max_tokens <= 4096 or not 1 <= timeout <= 600:
            raise ValueError("resource limits outside supported range")
        self.initialize()
        limits = {"max_calls_this_run": steps, "max_output_tokens_per_call": max_tokens, "http_socket_timeout_seconds": timeout, "external_actions": "none; only configured inference endpoint and local experimental database"}
        for remaining in range(steps, 0, -1):
            observation = self.observe(remaining, limits)
            with self.db:
                step_id = self.db.execute("INSERT INTO research_steps(observation, backend) VALUES (?, ?)", (canonical(observation), canonical(backend))).lastrowid
            try:
                raw = decide(observation)
                with self.db:
                    self.db.execute("UPDATE research_steps SET raw=? WHERE id=?", (canonical(raw), step_id))
                decision = validate_decision(json.loads(raw["content"]))
                with self.db:
                    self.db.execute("UPDATE research_steps SET decision=? WHERE id=?", (canonical(decision), step_id))
                result = self.execute(step_id, decision["action"])
            except (ValueError, KeyError, TypeError, urllib.error.URLError, TimeoutError) as error:
                result = {"error": type(error).__name__, "detail": str(error)[:1000]}
            with self.db:
                self.db.execute("UPDATE research_steps SET result=? WHERE id=?", (canonical(result), step_id))
            if result.get("stopped") or result.get("error") in ("URLError", "HTTPError", "TimeoutError"):
                break
        return self.history()


def chat_decision(observation, endpoint, model, max_tokens, timeout=600, *, system=SYSTEM):
    payload = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": canonical(observation)}], "temperature": 0.6, "max_tokens": max_tokens}
    request = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", data=canonical(payload).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("CONTINUUM_API_KEY", "local")})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read(262145)
    if len(body) > 262144:
        raise ValueError("response exceeded byte limit")
    data = json.loads(body)
    choice = data["choices"][0]
    return {"content": choice["message"].get("content"), "finish_reason": choice.get("finish_reason"), "model": data.get("model"), "id": data.get("id"), "usage": data.get("usage")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--timeout", type=int, default=600, help="HTTP socket timeout in seconds, including queue wait")
    args = parser.parse_args()
    backend = {"kind": "live-model", "endpoint": args.endpoint, "model": args.model, "max_tokens": args.max_tokens, "http_socket_timeout_seconds": args.timeout}
    with Lab(args.db) as lab:
        history = lab.run(lambda obs: chat_decision(obs, args.endpoint, args.model, args.max_tokens, args.timeout), backend, args.steps, args.max_tokens, args.timeout)
        print(json.dumps({"selected": lab.selected(), "history": history}, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
