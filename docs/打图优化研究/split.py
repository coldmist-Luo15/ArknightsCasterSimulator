"""在不同开发记录之间检查筛选收益是否延续。历史候选曾使用过这些局。"""

import json

import numpy as np
from extract import here, read

rng = np.random.default_rng(1217)
groups = []
R = 500
for key, d in read(here / "matrix.json.gz").items():
    rows = {k: v for k, v in d["rows"].items() if k.split(".")[0].isdigit()}
    n, m = len(rows), len(d["names"])
    if n < 24 or m < 3:
        continue
    mat = np.array([[z[0] for z in row] for row in rows.values()])
    N = n // 2
    order = rng.random((R, n)).argsort(1)
    wins = mat[order].cumsum(1)
    score = wins[:, N - 1, :]
    test = wins[:, -1, :] - score
    noise = rng.random((R, m)) * 0.01

    def best(x, noise=noise):
        return (x + noise).argmax(1)

    def guard(x, noise=noise, score=score):
        a = 1 + (x[:, 1:] + noise[:, 1:]).argmax(1)
        return np.where(score[np.arange(R), a] > score[:, 0], a, 0)

    def keep(x, m=m, best=best):
        return best(x + np.eye(1, m) * 0.5)

    a = max(1, N // 4)
    ids = {
        "uniform_half": best(wins[:, N // 2 - 1, :]),
        "uniform_half_keep": keep(wins[:, N // 2 - 1, :]),
        "full": keep(score),
        "guard_quarter": guard(wins[:, a - 1, :]),
        "guard_half": guard(wins[:, N // 2 - 1, :]),
    }
    # 只在开发半边用配对净增与翻转数筛选，结果在另一半读取。
    idx = ids["guard_quarter"]
    first = mat[order[:, :N]]
    flips = (first[np.arange(R)[:, None], np.arange(N), idx[:, None]] != first[:, :, 0]).sum(1)
    delta_train = score[np.arange(R), idx] - score[:, 0]
    for t in (2, 3, 4):
        ids[f"gain{t}"] = np.where(delta_train >= t, idx, 0)
    for z in (0.5, 1, 1.5, 2):
        ids[f"disc{z}"] = np.where(delta_train >= z * np.sqrt(flips), idx, 0)
    report = {}
    for name, idx in ids.items():
        delta = test[np.arange(R), idx] - test[:, 0]
        report[name] = [
            float(np.mean(delta > 0)),
            float(np.mean(delta < 0)),
            float(np.mean(delta)),
            float(np.mean(idx != 0)),
            float(np.mean(delta)) * 100 / (n - N),
        ]
    groups.append((key, n, report))
out = {}
for minimum in [24, 60, 100]:
    block = [r for _, n, r in groups if n >= minimum]
    out[minimum] = {
        "count": len(block),
        "metrics": {k: np.mean([r[k] for r in block], axis=0).round(5).tolist() for k in block[0]},
    }
print(out)
(here / "split.json").write_text(json.dumps(out, indent=2), encoding="utf8")
