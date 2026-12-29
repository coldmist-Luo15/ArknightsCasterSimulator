"""R06 训练池分组交叉验证。只研究旧记录中的净胜标签。"""

import json
from collections import Counter
from itertools import zip_longest

import numpy as np
import torch
from extract import g, h, here, read

torch.set_num_threads(1)
allowed = {
    "arclight_native_wave_gravity_and_hostiles",
    "arclight_contract",
    "morphs_s3_splash_at_last_tracked_position",
    "tile_center_for_variable_enemy_hit_mount",
}


def records(p):
    d = read(p)
    assert not d["early_stopped"] and not d["pruned_count"] and d["from_frame"] == 0
    for i, x in enumerate(d["runs"]):
        assert (
            not x["combat_unresolved"]
            and not x["support_only"]
            and set(x["applied_rules"]) <= allowed
        )
        assert not any(a["participation"] == "support_only" for a in x["combat_scope"]["operators"])
        assert i == x["index"]
        y = i in d["summary"]["clean"]
        if y:
            assert x["scope_status"] == "observed" and x["outcome"] == "win"
        yield x, int(y)


def pair(x):
    return x["battle_random_seed"], x["map_random_seed"]


def paired():
    counts = Counter()
    frames = Counter()
    for p in sorted((h / "checks").glob("S02-train-*-detail.json")):
        for (a, w), (b, z) in zip(
            records(p), records(g / "checks" / p.name.replace("S02", "R06")), strict=True
        ):
            assert pair(a) == pair(b)
            f = next(
                (
                    min(v["frame"] for v in (i, j) if v)
                    for i, j in zip_longest(a["actions"], b["actions"])
                    if i != j
                ),
                0,
            )
            counts[f, w, z] += 1
            frames[f] += 1
    return {
        str(f): [counts[f, w, z] for w, z in [(1, 0), (0, 1), (1, 1), (0, 0)]]
        for f in sorted(frames)
    }


def features(x, f, mode):
    out = {}
    if mode in ("signals", "both"):
        for a in x["decisions"]:
            if a["frame"] <= f:
                t = a["frame"] // 30
                out["tick", t] = 1
                out["signal", t, str(a.get("signal"))] = 1
                if "dp" in a:
                    out["cost", t] = a["dp"] / 100
    if mode in ("kills", "both"):
        for k, v in x["killed_at"].items():
            if v <= f:
                out["kill", k] = 1
                out["age", k] = min(1.0, (f - v) / 900)
    return out


def model(x, y, test, mlp, seed):
    torch.manual_seed(seed)
    lin = torch.nn.Linear
    net = (
        torch.nn.Sequential(lin(x.shape[1], 16), torch.nn.ReLU(), lin(16, 1))
        if mlp
        else lin(x.shape[1], 1)
    )
    opt = torch.optim.AdamW(net.parameters(), lr=0.015, weight_decay=0.05)
    for _ in range(60):
        opt.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy_with_logits(net(x).flatten(), y)
        loss.backward()
        opt.step()
    return net(test).flatten().detach().sigmoid().numpy()


def bench(data, f, mode):
    rows = [
        (fold, features(x, f, mode), y)
        for fold, x, y in data
        if x["through_frame"] > f and not any(e[0] <= f for e in x["defeated"] + x["failed_inputs"])
    ]
    ys = np.array([y for _, _, y in rows])
    folds = np.array([i for i, _, _ in rows])
    pred = np.zeros((3, len(rows)))
    for i in range(5):
        train = folds != i
        hist = Counter(k for j, a, _ in rows if i != j for k in a)
        keys = sorted([k for k, n in hist.items() if n >= 10])
        x = torch.tensor([[a.get(k, 0.0) for k in keys] for _, a, _ in rows], dtype=torch.float32)
        y = torch.tensor(ys[train], dtype=torch.float32)
        pred[0, ~train] = ys[train].mean()
        for n in [1, 2]:
            pred[n, ~train] = np.mean(
                [model(x[train], y, x[~train], n == 2, s) for s in range(3)], axis=0
            )
    result = {"n": len(ys), "wins": int(sum(ys))}
    for name, p in zip(["constant", "linear", "mlp"], pred):
        stats = []
        for i in range(5):
            mask = folds == i
            pos = p[mask & (ys == 1)]
            neg = p[mask & (ys == 0)]
            diff = pos[:, None] - neg
            auc = ((diff > 0) + 0.5 * (diff == 0)).mean()
            cut = np.quantile(p[mask], 0.25)
            stats.append([auc, int(sum(pos < cut)), int(sum(p[mask] < cut))])
        result[name] = [
            round(float(np.mean([r[0] for r in stats])), 4),
            round(float(np.mean((p - ys) ** 2)), 5),
            sum(r[1] for r in stats),
            sum(r[2] for r in stats),
            [round(float(r[0]), 3) for r in stats],
        ]
    return result


if __name__ == "__main__":
    files = sorted(
        (g / "checks").glob("R06-train-*-detail.json"), key=lambda p: int(p.name.split("-")[2])
    )
    data = [(min(i // 5, 4), x, y) for i, p in enumerate(files) for x, y in records(p)]
    assert len({pair(x) for _, x, _ in data}) == len(data) == 2500
    assert len({read(p)["manifest"]["policy"]["sha256"] for p in files}) == 1
    out = {
        "paired": paired(),
        "wins": sum(y for _, x, y in data),
        "pending": sum(x["outcome"] == "unsettled" for _, x, _ in data),
        "results": {
            f"{f}_{m}": bench(data, f, m)
            for f in [6476, 7582, 8405]
            for m in ["signals", "kills", "both"]
        },
    }
    (here / "prediction.json").write_text(json.dumps(out, indent=2), encoding="utf8")
    print(out)
