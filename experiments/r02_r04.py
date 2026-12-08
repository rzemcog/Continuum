"""R02/R04: differentiation and retention with factorial synthetic images."""
import argparse
import copy
import json
import platform
import statistics
import sys
import torch
from torch import nn

TASKS = ("shape", "orientation", "texture")


def data(seed, n):
    g = torch.Generator().manual_seed(seed)
    y = torch.tensor([[i >> 2 & 1, i >> 1 & 1, i & 1] for i in range(8)]).repeat(n // 8, 1)
    y = y[torch.randperm(n, generator=g)]
    grid = torch.arange(24).float() - 11.5
    x = grid[None, None, :] - torch.randint(-2, 3, (n, 1, 1), generator=g)
    z = grid[None, :, None] - torch.randint(-2, 3, (n, 1, 1), generator=g)
    long = 6.5 + 2 * torch.rand(n, 1, 1, generator=g)
    short = 3 + 1.5 * torch.rand(n, 1, 1, generator=g)
    vertical = y[:, 1, None, None].bool()
    u = x / torch.where(vertical, short, long)
    v = z / torch.where(vertical, long, short)
    mask = torch.where(y[:, 0, None, None].bool(), u.square() + v.square() <= 1,
                       (u.abs() <= 1) & (v.abs() <= 1))
    phase = torch.randint(0, 4, (n, 1, 1), generator=g)
    stripe = torch.where((x + z + phase).remainder(4) < 2, 1.0, 0.2)
    ink = torch.where(y[:, 2, None, None].bool(), stripe, 1.0)
    return (mask * ink + 0.08 * torch.randn(n, 24, 24, generator=g)).clamp(0, 1)[:, None], y


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Flatten(), nn.Linear(576, 64), nn.ReLU(),
                                     nn.Linear(64, 32), nn.ReLU())
        self.heads = nn.ModuleList(nn.Linear(32, 2) for _ in TASKS)

    def forward(self, x, task):
        return self.heads[task](self.encoder(x))


def train(model, dataset, tasks, seed, steps):
    x, y = dataset
    g = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=0.003)
    for _ in range(steps):
        idx = torch.randint(len(x), (64,), generator=g)
        h = model.encoder(x[idx])
        loss = sum(nn.functional.cross_entropy(model.heads[t](h), y[idx, t])
                   for t in tasks) / len(tasks)
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model


@torch.no_grad()
def score(model, dataset):
    x, y = dataset
    h = model.encoder(x)
    return dict(zip(TASKS, [float((head(h).argmax(1) == y[:, t]).float().mean())
                            for t, head in enumerate(model.heads)]))


def probe(model, calibration, test, seed):
    # Equal linear readouts of frozen features, not spontaneous new task abilities.
    with torch.no_grad():
        h = model.encoder(calibration[0])
        h_test = model.encoder(test[0])
    torch.manual_seed(seed)
    head = nn.Linear(32, 6)
    opt = torch.optim.Adam(head.parameters(), lr=0.01)
    for _ in range(150):
        logits = head(h).reshape(-1, 3, 2)
        loss = nn.functional.cross_entropy(logits.reshape(-1, 2), calibration[1].flatten())
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        pred = head(h_test).reshape(-1, 3, 2).argmax(2)
        return dict(zip(TASKS, (pred == test[1]).float().mean(0).tolist()))


def run(seed, pre_steps, branch_steps):
    torch.manual_seed(seed)
    base = seed * 1000
    ancestor = train(Net(), data(base + 1, 1024), (0,), base + 10, pre_steps)
    test, calibration = data(base + 2, 1024), data(base + 3, 512)
    experience = [data(base + 4, 1024), data(base + 5, 1024)]
    models = {"ancestor": ancestor}
    # Cross the two data pools with task labels to separate supervision and pool effects.
    for pool in range(2):
        for task in (1, 2):
            models[f"{TASKS[task]}_{pool}"] = train(copy.deepcopy(ancestor), experience[pool],
                                                      (task,), base + 20 + pool, branch_steps)
    for task in (1, 2):
        models[f"{TASKS[task]}_retention"] = train(copy.deepcopy(ancestor), experience[0],
                                                    (0, task), base + 20, branch_steps)
        frozen = copy.deepcopy(ancestor)
        frozen.encoder.requires_grad_(False)
        models[f"{TASKS[task]}_frozen"] = train(frozen, experience[0], (task,), base + 20, branch_steps)
    a, b = models["orientation_0"], models["texture_1"]
    merged = copy.deepcopy(ancestor)
    with torch.no_grad():
        for dest, pa, pb in zip(merged.encoder.parameters(), a.encoder.parameters(), b.encoder.parameters()):
            dest.copy_((pa + pb) / 2)
    merged.heads[1] = copy.deepcopy(a.heads[1])
    merged.heads[2] = copy.deepcopy(b.heads[2])
    models["merged"] = merged
    combined = tuple(torch.cat([p[i] for p in experience]) for i in range(2))
    models["joint"] = train(copy.deepcopy(ancestor), combined, (0, 1, 2), base + 30, 2 * branch_steps)
    assert all(p.data_ptr() != q.data_ptr() for p, q in zip(ancestor.parameters(), a.parameters()))
    assert all(torch.equal(p, q) for p, q in zip(ancestor.encoder.parameters(), frozen.encoder.parameters()))
    return {name: {"direct": score(model, test), "probe": probe(model, calibration, test, base + 40)}
            for name, model in models.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 22, 33, 44, 55])
    parser.add_argument("--pre-steps", type=int, default=400)
    parser.add_argument("--branch-steps", type=int, default=200)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    runs = {str(seed): run(seed, args.pre_steps, args.branch_steps) for seed in args.seeds}
    summary = {}
    for name in next(iter(runs.values())):
        summary[name] = {}
        for kind in ("direct", "probe"):
            summary[name][kind] = {}
            for task in TASKS:
                values = [r[name][kind][task] for r in runs.values()]
                summary[name][kind][task] = {"mean": statistics.mean(values),
                                              "sd": statistics.stdev(values) if len(values) > 1 else 0.0}
    print(json.dumps({"environment": {"python": sys.version.split()[0], "torch": torch.__version__,
                                     "platform": platform.platform(), "threads": 1},
                      "config": vars(args), "runs": runs, "summary": summary}, indent=2))


if __name__ == "__main__":
    main()
