"""One participant-authored inheritance rule, evaluated after it is frozen."""
import argparse
import json
import urllib.error
from pathlib import Path

from continuum.inheritance import Population, ROLES
from continuum.lab import bounded_string, chat_decision
from continuum.mechanisms import (CALIBRATION, FEATURES, SELECTIVE, TARGET_ONLY,
                                  choose, evaluate_scenario, scenario, summarize,
                                  validate_rule)
from continuum.workbench import DEV, digest


# Fresh phrases and scenario seeds for the participant follow-up to the control pilot.
EVALUATION = {
    "calculate": ["compute the overall expenditure", "calculate the net income", "multiply the given amounts", "divide the total by the count", "solve the numerical expression", "compute the annual average"],
    "recall": ["retrieve our earlier discussion", "remember my saved settings", "recall the agreed project scope", "retrieve the previous note", "remember our last decision", "recall my original question"],
    "search": ["find recently published evidence", "look up the official guidance", "search online for public information", "find the current software release", "search recent scientific reports", "look up the latest price"],
}
SYSTEM = """You are a Continuum research participant studying a small persistent text-routing system. You can change its developmental rule for choosing whether and from whom to inherit a missing specialist. You are given calibration results for competing alternatives, including the observed effects on the acquired skill, the existing skill, and recall. Choose a research question and an explicit criterion, then propose one executable rule to investigate. You may prioritize acquisition, retention, exploration, or other trade-offs measurable in this experiment. No universal improvement objective is imposed. Your rule will be frozen before evaluation on new scenarios and new phrases. You will not be given those scenarios or their evaluation results before proposing. The environment preserves all branches and independently measures outcomes. Return exactly one JSON object with question, criterion, reason (each a nonempty string, maximum 1000 characters) and rule (an object matching the supplied schema). Return JSON only. External authorization, budgets, datasets and code are operator-controlled."""


def observation(rows):
    cases = []
    for row in rows:
        target = row["target"]
        retained = next(role for role in ROLES if role != target)
        cases.append({"target_role": target, "options": [
            {"development_delta": opt["delta"], "calibration_accuracy": {
                "target": scores[target], "retained": scores[retained], "recall": scores["recall"]}}
            for opt, scores in zip(row["options"], row["outcomes"])]})
    return {"cases": cases, "option_zero": "keep current specialist; options 1-3 are donor adoptions",
            "rule_schema": {"weights": dict.fromkeys(FEATURES, "finite number in [0,4], at least one nonzero"),
                            "floors": dict.fromkeys(FEATURES, "finite number in [-1,0]")},
            "rule_execution": "Ignore donors below any floor. Select largest strictly positive weighted sum of development deltas. Keep on ties with zero; otherwise first highest-scoring eligible donor.",
            "control_rules": {"selective": SELECTIVE, "target_only": TARGET_ONLY},
            "control_summary": summarize(rows), "development_examples_per_role": 2,
            "calibration_examples_per_role": 3}


def validate_proposal(value):
    if not isinstance(value, dict) or set(value) != {"question", "criterion", "reason", "rule"}:
        raise ValueError("expected question, criterion, reason and rule")
    if not all(bounded_string(value[k], 1000) for k in ("question", "criterion", "reason")):
        raise ValueError("invalid research statement")
    validate_rule(value["rule"])
    return value


def run(path, decide, backend, calibration_count=12, evaluation_count=48):
    if not 1 <= calibration_count <= 64 or not 1 <= evaluation_count <= 64:
        raise ValueError("invalid scenario count")
    if Path(path).exists():
        raise ValueError("use a new database to preserve previous runs")
    rules = {"selective": SELECTIVE, "target_only": TARGET_ONLY}
    with Population(path) as pop:
        versions = {name: pop.save(None, {"rule": rule}, {"kind": "development_rule", "name": name}) for name, rule in rules.items()}
        calibration = [evaluate_scenario(pop, scenario(pop, seed), rules, CALIBRATION) for seed in range(calibration_count)]
        obs = observation(calibration)
        # Commit the precise observation before invoking the participant.
        request = pop.save(versions["selective"], {"rule": SELECTIVE},
                           {"kind": "rule_request", "observation": obs, "backend": backend})
        raw, proposal, error = None, None, None
        try:
            raw = decide(obs)
            proposal = validate_proposal(json.loads(raw["content"]))
        except (ValueError, KeyError, TypeError, RecursionError, urllib.error.URLError, TimeoutError) as exc:
            error = {"type": type(exc).__name__, "detail": str(exc)[:1000]}
        # Preserve the raw response and validation status even when no rule is executable.
        response = pop.save(request, {"rule": SELECTIVE}, {"kind": "rule_response", "raw": raw, "proposal": proposal, "error": error})
        evaluation = []
        if proposal is not None:
            rules["candidate"] = proposal["rule"]
            versions["candidate"] = pop.save(response, {"rule": proposal["rule"]}, {"kind": "development_rule", "name": "candidate"})
            for row in calibration:
                row["choices"]["candidate"] = choose(row["options"], proposal["rule"])
            # Candidate revision already exists before any fresh evaluation scenario is generated.
            evaluation = [evaluate_scenario(pop, scenario(pop, seed), rules, EVALUATION) for seed in range(2000, 2000 + evaluation_count)]
        return {"backend": backend, "request_revision": request, "response_revision": response,
                "raw": raw, "proposal": proposal, "error": error, "rules": rules, "rule_versions": versions,
                "datasets": {"development": digest(DEV), "calibration": digest(CALIBRATION), "evaluation": digest(EVALUATION)},
                "calibration": calibration, "calibration_summary": summarize(calibration),
                "evaluation": evaluation, "evaluation_summary": summarize(evaluation) if evaluation else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--endpoint", required=True, help="Previously verified operator-authorized /v1 endpoint")
    parser.add_argument("--model", required=True, help="Previously verified served model identifier")
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    if not 1 <= args.max_tokens <= 4096 or not 1 <= args.timeout <= 600:
        parser.error("resource limits outside supported range")
    backend = {"kind": "live-model", "endpoint": args.endpoint, "model": args.model,
               "max_calls": 1, "max_tokens": args.max_tokens, "http_socket_timeout_seconds": args.timeout}
    result = run(args.db, lambda obs: chat_decision(obs, args.endpoint, args.model, args.max_tokens, args.timeout, system=SYSTEM), backend)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
