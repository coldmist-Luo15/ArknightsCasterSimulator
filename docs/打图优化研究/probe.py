"""将前段击杀信号迁到另一条条件轴，隔离交叠种子。"""

import json
import re
from collections import Counter
from math import comb

import numpy as np
import torch
from extract import g, h, here, read, runs
from predict import features, model, pair, records


def selected(paths):
    return [
        (x, y)
        for p in paths
        for x, y in records(p)
        if x["through_frame"] > 7582
        and not any(e[0] <= 7582 for e in x["defeated"] + x["failed_inputs"])
    ]


def describe(rows):
    tab = Counter()
    for x, y in rows:
        flags = tuple(
            int(x["killed_at"].get("w0-f8-" + k, 99999) <= 7582)
            for k in ["a2-n1", "a5-n0", "a5-n1"]
        )
        tab[flags, y] += 1
    return {
        "".join(map(str, k)): [tab[k, 1], tab[k, 0] + tab[k, 1]]
        for k in sorted({k for k, y in tab})
    }


def transfer():
    train = sorted((g / "checks").glob("R06-train-*-detail.json"))
    test = sorted((h / "checks").glob("S02-train-*-detail.json"))
    other = [p for p in train if int(p.name.split("-")[2]) >= 9600000]

    def flat(files):
        return {t for p in files for x, y in records(p) for t in pair(x)}

    assert not flat(other) & flat(test)
    a, b = selected(other), selected(test)
    out = {"train": describe(a), "test": describe(b), "all_R06": describe(selected(train))}
    hist = Counter(k for x, y in a for k in features(x, 7582, "kills"))
    keys = sorted(k for k, n in hist.items() if n >= 10)

    def vec(rows):
        return torch.tensor(
            [[v.get(k, 0.0) for k in keys] for v in (features(x, 7582, "kills") for x, y in rows)],
            dtype=torch.float32,
        )

    A, B = vec(a), vec(b)
    y = torch.tensor([y for x, y in a], dtype=torch.float32)
    Y = np.array([y for x, y in b])

    def score(p):
        delta = p[Y == 1, None] - p[Y == 0]
        low = p < np.quantile(p, 0.25)
        return [
            round(float(((delta > 0) + 0.5 * (delta == 0)).mean()), 4),
            int(sum(low)),
            int(sum(Y[low])),
        ]

    probs = {}
    for mlp in [False, True]:
        probs[mlp] = np.mean([model(A, y, B, mlp, s) for s in range(3)], axis=0)
        out["mlp" if mlp else "linear"] = score(probs[mlp])
    out["single"] = score(
        np.array([int(x["killed_at"].get("w0-f8-a2-n1", 99999) <= 7582) for x, y in b])
    )
    for label, rows in [("train", a), ("test", b)]:
        counts = []
        for x, y in rows:
            for group, key in [("B22", "a2"), ("B24", "a5")]:
                assert x["kills_by_batch"].get(group, 0) == sum(
                    k.startswith("w0-f8-" + key + "-") for k in x["killed_at"]
                )
            counts.append(
                sum(
                    t <= 7582 and k.startswith(("w0-f8-a2-", "w0-f8-a5-"))
                    for k, t in x["killed_at"].items()
                )
            )
        out[label + "_by_count"] = {
            str(n): [sum(y for (_, y), z in zip(rows, counts) if z == n), counts.count(n)]
            for n in sorted(set(counts))
        }
        if label == "test":
            out["four_count"] = score(np.array(counts))
    rng = np.random.default_rng(7582)

    def matrix(vals):
        v = vals[Y == 1, None] - vals[Y == 0]
        return (v > 0) + 0.5 * (v == 0)

    # 对同一测试集两种分数的 AUC 差分层配对重采样。固定训练模型。
    diff = matrix(probs[True]) - matrix(np.array(counts))
    r, c = diff.shape

    def weights(m):
        return rng.multinomial(m, np.full(m, 1 / m), size=5000)

    samples = ((weights(r) @ diff) * weights(c)).sum(1) / (r * c)
    out["mlp_minus_four_count_ci"] = np.quantile(samples, [0.025, 0.975]).tolist()
    out["counts"] = [len(a), sum(label for _, label in a), len(b), int(Y.sum())]
    return out


def dimo():
    root = runs / "2026-12-17-dimo-835"
    s = (root / "search_log.md").read_text(encoding="utf8").split("|V079 复核|")[-1]
    lines = [l for l in s.splitlines() if " 回放|" in l and "/57" in l]
    leaks = Counter(re.search(r"/57，(\S+)", l)[1] for l in lines if "/57，" in l)
    out = {"n": len(lines), "first": leaks}
    for code in ["W01", "W04", "V07"]:
        p = runs.parent / ".arkdata" / "dimo825" / f"{code}.json"
        if not p.exists():
            continue
        d = read(p)
        assert not d["combat_unresolved"] and not any(
            x["participation"] == "support_only" for x in d["combat_scope"]["operators"]
        )
        assert {x["rule"] for x in d["applied_rules"]} == {
            "dimo_contract",
            "dimo_native_waves_and_print",
        }
        target = "w0-f1-a11-n0"
        dmg = Counter()
        locks = Counter()
        hits = []
        for e in d["events"]:
            if e.get("target") == target:
                amount = e.get("effective_damage", 0) + e.get("damage_q32", 0) / 2**32
                if amount:
                    hits.append(e["frame"])
                    dmg[e["kind"]] += amount
            if e["frame"] >= 3415 and e["kind"] == "logos_lock_hit":
                locks[e["target"]] += 1
        out[code] = {
            "scope": d["combat_scope"]["status"],
            "frame": d["through_frame"],
            "hits": [min(hits), max(hits)],
            "damage": dmg,
            "locks": locks,
            "hp": 72500 - sum(dmg.values()),
        }
    return out


if __name__ == "__main__":
    out = {"transfer": transfer(), "dimo": dimo()}
    paired = read(here / "prediction.json")["paired"]
    n = sum(z[0] + z[1] for z in paired.values())
    b = sum(z[1] for z in paired.values())
    out["paired_exact_p"] = min(1, 2 * sum(comb(n, k) for k in range(min(b, n - b) + 1)) / 2**n)
    (here / "probe.json").write_text(json.dumps(out, indent=2), encoding="utf8")
    print(out)
