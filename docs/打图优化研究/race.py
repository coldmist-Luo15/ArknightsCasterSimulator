"""同一开发池内的筛选回测。比较工作量单位为候选×局，独立组不纳入。"""

import json

import numpy as np
from extract import here, read

rng = np.random.default_rng(815)
R = 500


def trial(key, d):
    rows = [v for k, v in sorted(d["rows"].items()) if k.split(".")[0].isdigit()]
    n = len(rows)
    m = len(d["names"])
    if n < 24 or m < 3:
        return
    assert d["names"][0] == "原" and not d["end"] and d["n"] == len(d["rows"])
    w, frames, issue = [np.array([[z[i] for z in row] for row in rows]) for i in range(3)]
    assert np.all(w <= 1 - issue)
    gold = w.sum(axis=0)
    order = rng.random((R, n)).argsort(1)
    wins = w[order].cumsum(1)
    noise = rng.random((R, m))

    def rank(arr):
        return np.argsort(-(arr + noise * 0.01), axis=1)

    def pick(arr):
        return rank(arr)[:, 0]

    a = n // 4
    b = n // 2
    k = (m + 1) // 2
    c = a + (b - a) * m // k
    partial = wins[:, a - 1, :]

    def race(score):
        top = rank(score)[:, :k]
        masked = np.full((R, m), -1)
        np.put_along_axis(masked, top, np.take_along_axis(wins[:, c - 1, :], top, axis=1), axis=1)
        return pick(masked)

    bonus = np.eye(1, m) * 0.5
    proxy = np.where(issue, 0, frames)[order[:, :a]].mean(1)
    scores = {
        "control": np.zeros(R, dtype=int),
        "uniform": pick(wins[:, b - 1, :]),
        "uniform_keep": pick(wins[:, b - 1, :] + bonus),
        "race": race(partial),
        "race_frame": race(partial + proxy / 1e6),
        "race_keep": race(partial + bonus),
    }
    # 对照与一条挑战轴补齐全池。第一轮与补齐合计固定对照成本。
    # 对照同样先跑，以便复用 match_old 的动作核验。
    # 仅计分叉后到各自结算的逻辑帧，前缀恢复和调度没有计时。
    suffix = frames - d["start"]
    assert np.all(suffix >= 0)
    sum_frames = suffix[order].cumsum(1)
    frame_cost = {"all": int(suffix.sum())}
    guards = {}
    for frac in (0.125, 0.25, 0.5):
        size = max(1, int(frac * n))
        chosen = 1 + np.argmax(wins[:, size - 1, 1:] + noise[:, 1:], axis=1)
        first = sum_frames[:, size - 1, :]
        rest = sum_frames[:, -1, :] - first
        cost = first.sum(1) + rest[:, 0] + rest[np.arange(R), chosen]
        frame_cost[str(frac)] = float(np.mean(cost))
        kept = np.where(gold[chosen] > gold[0], chosen, 0)
        guards[str(frac)] = [
            size * m + 2 * (n - size),
            float(np.mean(gold[kept] == gold.max())),
            float(np.mean(gold.max() - gold[kept])),
            float(np.mean(gold[kept] > gold[0])),
        ]
        assert np.all(gold[kept] >= gold[0])
    # 严格小于当前已观测最高胜数的上界才淘汰，完整保留并列。
    best = wins.max(2, keepdims=True)
    out = wins + (n - 1 - np.arange(n))[None, :, None] < best
    assert not np.any(out[:, :, gold == gold.max()])
    exact_cost = 1 + np.sum(~out[:, :-1, :], axis=1)
    # 非因果事后统计只做对照，不作为搜索输入。
    return {
        "guards": guards,
        "suffix_frames": frame_cost,
        "key": key,
        "n": n,
        "m": m,
        "gold": gold.tolist(),
        "gain": int(gold.max() - gold[0]),
        "cost": n * m,
        "uniform_cost": b * m,
        "race_cost": a * m + (c - a) * k,
        "exact_cost": float(exact_cost.sum(1).mean()),
        "metrics": {
            name: [
                float(np.mean(gold[t] == gold.max())),
                float(np.mean(gold.max() - gold[t])),
                float(np.mean(gold[t] < gold[0])),
                float(np.mean(gold[t] > gold[0])),
            ]
            for name, t in scores.items()
        },
    }


if __name__ == "__main__":
    data = read(here / "matrix.json.gz")
    trials = [z for key, d in data.items() if (z := trial(key, d))]
    groups = {}
    for name, ts in [
        ("all", trials),
        ("gain", [t for t in trials if t["gain"]]),
        ("flat", [t for t in trials if not t["gain"]]),
    ]:
        groups[name] = dict(
            count=len(ts),
            **{
                k: round(sum(t[k] for t in ts), 2)
                for k in ["cost", "uniform_cost", "race_cost", "exact_cost"]
            },
            metrics={
                k: np.mean([t["metrics"][k] for t in ts], axis=0).round(4).tolist()
                for k in trials[0]["metrics"]
            },
        )
        groups[name]["guards"] = {
            k: [
                sum(t["guards"][k][0] for t in ts),
                *np.mean([t["guards"][k][1:] for t in ts], axis=0).round(4).tolist(),
            ]
            for k in ts[0]["guards"]
        }
        groups[name]["suffix_frames"] = {
            k: round(sum(t["suffix_frames"][k] for t in ts)) for k in ts[0]["suffix_frames"]
        }
        print(name, groups[name]["suffix_frames"])
    (here / "race.json").write_text(
        json.dumps({"groups": groups, "trials": trials}, indent=2), encoding="utf8"
    )
