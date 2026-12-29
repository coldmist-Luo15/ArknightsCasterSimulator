"""从批次清单生成至多两个批次的击杀数指标，选择仅使用来源轴的开发数据。"""

import json
from collections import Counter, defaultdict
from itertools import combinations

from extract import g, h, here, read, runs
from predict import pair, records


def auc(counts):
    pos = sum(w for w, n in counts.values())
    neg = sum(n - w for w, n in counts.values())
    assert pos and neg
    earlier = 0
    wins = 0
    for k, (w, n) in sorted(counts.items()):
        wins += w * (earlier + 0.5 * (n - w))
        earlier += n - w
    return wins / (pos * neg)


def observations(rows, frame, batches):
    result = []
    for x, y in rows:
        if x["through_frame"] <= frame or any(
            e[0] <= frame for e in x["defeated"] + x["failed_inputs"]
        ):
            continue
        counter = Counter(batches[uid] for uid, t in x["killed_at"].items() if t <= frame)
        result.append((counter, y))
    return result


def test(obs, batch):
    counts = defaultdict(lambda: [0, 0])
    for counter, y in obs:
        row = counts[sum(counter[b] for b in batch)]
        row[0] += y
        row[1] += 1
    return {"batches": batch, "auc": round(auc(counts), 5), "counts": dict(sorted(counts.items()))}


def choose(obs):
    varied = sorted(k for k in {b for c, y in obs for b in c} if len({c[k] for c, y in obs}) > 1)
    choices = [test(obs, k) for size in (1, 2) for k in combinations(varied, size)]
    return sorted(choices, key=lambda d: (-d["auc"], len(d["batches"]), d["batches"]))


def run():
    root = runs / "2026-12-09-arclight-825b"
    batches = {
        x["uid"]: x["b"] for name in ("routes", "children") for x in read(root / (name + ".json"))
    }
    assert len(batches) == 54
    a = [
        z
        for p in sorted((g / "checks").glob("R06-train-*-detail.json"))
        if int(p.name.split("-")[2]) >= 9600000
        for z in records(p)
    ]
    b = [z for p in sorted((h / "checks").glob("S02-train-*-detail.json")) for z in records(p)]
    assert {v for x, _ in a for v in pair(x)}.isdisjoint(v for x, _ in b for v in pair(x))
    for x, y in a + b:
        assert Counter(batches[uid] for uid in x["killed_at"]) == Counter(x["kills_by_batch"])
    out = {}
    for t in (6476, 6850, 7058, 7350, 7450, 7498, 7535, 7582, 7650, 7800, 8405, 9050, 10040):
        left = observations(a, t, batches)
        right = observations(b, t, batches)
        options = choose(left)
        if not options:
            continue
        winner = options[0]
        out[t] = {"n": len(options), "best": winner, "transfer": test(right, winner["batches"])}
        print(t, len(options), winner["batches"], winner["auc"], out[t]["transfer"]["auc"])
    (here / "mine.json").write_text(json.dumps(out, indent=2), encoding="utf8")


if __name__ == "__main__":
    run()
