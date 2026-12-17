"""Descriptive reanalysis of reported DecentMem v1 Tables 1-2, not a replication."""
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ("AIME", "MBPP", "ALFWorld", "BBH")
CENTRAL = ("MetaGPT", "ChatDev", "G-Memory")
METHODS = {"None", "DecentMem", *CENTRAL}


def summary(deltas):
    return {
        "n": len(deltas),
        "wins": sum(d > 0 for d in deltas),
        "ties": sum(d == 0 for d in deltas),
        "losses": sum(d < 0 for d in deltas),
        "mean_delta_pp": float(round(sum(deltas) / len(deltas), 4)),
        "min_delta_pp": float(min(deltas)),
        "max_delta_pp": float(max(deltas)),
    }


def analyze():
    groups = defaultdict(dict)
    with (HERE / "decentmem_v1_scores.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = row["backbone"], row["framework"]
            assert row["method"] not in groups[key]
            groups[key][row["method"]] = {t: Decimal(row[t]) for t in TASKS}
    assert len(groups) == 15
    assert all(set(g) == METHODS for g in groups.values())
    cells = []
    block_deltas = []
    for (model, framework), scores in groups.items():
        avg = lambda m: sum(scores[m].values()) / len(TASKS)
        block_deltas.append(avg("DecentMem") - max(avg(m) for m in CENTRAL))
        for task in TASKS:
            value = scores["DecentMem"][task]
            best = max(scores[m][task] for m in CENTRAL)
            cells.append({
                "backbone": model, "framework": framework, "task": task,
                "best_central": [m for m in CENTRAL if scores[m][task] == best],
                "delta_best_central": value - best,
                "delta_g_memory": value - scores["G-Memory"][task],
                "delta_no_memory": value - scores["None"][task],
            })
    result = {
        "source": "https://arxiv.org/html/2605.22721v1#S6",
        "unit": "reported percentage-point score difference; AIME24/25 combined",
        "block_average_vs_best_central_average": summary(block_deltas),
        "task_cell_vs_best_central": summary([c["delta_best_central"] for c in cells]),
        "task_cell_vs_g_memory": summary([c["delta_g_memory"] for c in cells]),
        "task_cell_vs_no_memory": summary([c["delta_no_memory"] for c in cells]),
        "by_framework": {
            f: summary([c["delta_best_central"] for c in cells if c["framework"] == f])
            for f in sorted({c["framework"] for c in cells})
        },
        "by_task": {
            t: summary([c["delta_best_central"] for c in cells if c["task"] == t])
            for t in TASKS
        },
        "non_wins": [
            {**c, **{k: float(v) for k, v in c.items() if isinstance(v, Decimal)}}
            for c in cells if c["delta_best_central"] <= 0
        ],
    }
    assert len(cells) == 60
    return result


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
