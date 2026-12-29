"""对已经存在的双轴开发局预测切换增益，排除未来字段，冻结后半组。仅研究端需要 Torch。"""

import json
from collections import Counter, defaultdict

import torch
from decision_audit import FRAME, groups, history
from extract import here

from tools.axis_signal import sample


def features(row, batches, recent):
    # 只看有时间戳的历史。旧表的阻挡位置由该局完整召唤记录映射，不能用来做现场特征。
    values = []
    for name, targets in sorted(batches.items()):
        deaths = [row["killed_at"][k] for k in targets if row["killed_at"].get(k, FRAME + 1) <= FRAME]
        values.append(len(deaths))
        if recent:
            for seconds in (1, 3, 6):
                values.append(sum(f > FRAME - 30 * seconds for f in deaths))
                values.append(
                    int(any(FRAME - 30 * seconds < f <= FRAME and tag == name for f, tag, _ in row["blocks"]))
                )
    return tuple(values)


def summarize(rows, decisions):
    record = Counter()
    signatures = defaultdict(Counter)
    for (before, after, key), choose in zip(rows, decisions, strict=True):
        record["switch"] += choose
        result = after if choose else before
        record["wins"] += result
        record["rescued"] += result and not before
        record["harmed"] += not result and before
        record["baseline"] += before
        record["alternative"] += after
        record["flip"] += before != after
        signatures[key][0] += before
        signatures[key][1] += after
    return dict(
        active=len(rows),
        distinct=len(signatures),
        ceiling=sum(max(v.values()) for v in signatures.values()),
        **record,
        vs_better=record["wins"] - max(record["baseline"], record["alternative"]),
    )


def predict(train, test, mlp):
    inputs = torch.tensor([k for a, b, k in train + test], dtype=torch.float32)
    y = torch.tensor([int(b) - int(a) for a, b, k in train], dtype=torch.float32)
    # 常数列只按前半组识别。测试组的极值、频数都不决定归一化或选列。
    lo, hi = torch.aminmax(inputs[: len(train)], dim=0)
    useful = hi > lo
    x = (inputs[:, useful] - lo[useful]) / (hi - lo)[useful]
    if not x.shape[1]:
        return [y.mean().item() > 0] * len(x), 0
    predictions = []
    for seed in (0, 1, 2):
        torch.manual_seed(seed)
        layer = torch.nn.Linear
        net = (
            torch.nn.Sequential(layer(x.shape[1], 16), torch.nn.ReLU(), layer(16, 1))
            if mlp
            else layer(x.shape[1], 1)
        )
        opt = torch.optim.AdamW(net.parameters(), lr=0.015, weight_decay=0.05)
        for _ in range(60):
            opt.zero_grad()
            loss = torch.nn.functional.mse_loss(net(x[: len(train)]).flatten(), y)
            loss.backward()
            opt.step()
        predictions.append(net(x).flatten().detach())
    return (torch.stack(predictions).mean(dim=0) > 0).tolist(), x.shape[1]


def audit():
    torch.set_num_threads(1)
    batches = groups()
    pairs = list(history())
    assert len(pairs) == 1000
    result = dict(frame=FRAME, split=500, torch=torch.__version__, target="clean(S02) - clean(R06)")
    for name, recent in (("counts", False), ("recent", True)):
        sides = [[], []]
        excluded = [Counter(), Counter()]
        for i, (a, b, change) in enumerate(pairs):
            row = sample(a, b, FRAME, change)
            part = int(i >= 500)
            if row["status"] != "active":
                excluded[part][row["status"]] += 1
                continue
            key = features(a, batches, recent)
            assert key == features(b, batches, recent)
            sides[part].append((row["original"], row["candidate"], key))
        train, test = sides
        summary = result[name] = dict(excluded=excluded)
        for model in ("linear", "mlp"):
            choices, dims = predict(train, test, model == "mlp")
            summary[model] = dict(
                columns=dims,
                train=summarize(train, choices[: len(train)]),
                check=summarize(test, choices[len(train) :]),
            )
    return result


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, ensure_ascii=False))
    (here / "paired_gain.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
