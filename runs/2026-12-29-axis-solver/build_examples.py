"""从验收档案构建单文件浏览器和可导入的 15 组示例。运行包本身不含攻略。"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.axis_batch import prepare_request, sample_pairs
from tools.axis_compare import clean, environment, pair, read_report, settled
from tools.axis_document import DIRECTIONS, KINDS, coord
from tools.axis_library import import_stage
from tools.eval_seeds import fingerprint

LABELS = {
    "CE-5": (
        "机密情报押运",
        "阵容和手数不变。莫菲丝第二、三次开技改从 F2494、F4710 等技力，不再等指定敌人到格。",
    ),
    "CV-4": (
        "缺席的人",
        "艾雅法拉 S3 放 C7 向右，莫菲丝改用 S1，在 C6 向左接手。原轴能通关，但每局都有人漏过。",
    ),
    "CV-EX-7": ("子弹出膛", "保留站位和前十手。第十一手让莫菲丝从 F7200 等技力，取消指定敌人到格的前提。"),
    "5-9": ("孽生恶物", "在原有三名术师外加入爱丽丝 S2，在 D7 向下补尾段。比较原先过关却漏怪的局。"),
    "4-2": ("雨中漫步", "单人精简在扩样后漏怪。改让艾雅法拉 S3 先在 E6 向右，莫菲丝 S2 在 E7 接手。"),
    "SK-3": ("哨所清剿", "同一位莫菲丝站 E6 向右。保留以敌人抵达 F6 为条件的第二手，覆盖单次部署守不住的局。"),
    "H5-1": ("炼狱行动-1", "同样六人，保留 13 手的原验收版。手动晚按仍有风险，换序和延迟检查单独记录。"),
    "S5-2": ("盘踞-2", "在 F8 向左部署爱丽丝。原轴在历史反例中失守过，这批新局没有重现该差异。"),
    "S3-6": ("集火-1", "原轴由两名术师接力。保留方案改为莫菲丝在 E8 向左，用 S3 单人承担。"),
    "2-2": ("兵不接刃", "夜烟、阿米娅和爱丽丝沿用三处站位，只保留三手部署。这批种子的可辨战况只有一种。"),
    "1-9": ("溃散", "莫菲丝在 D9 向下部署。省去两次需要手动等敌人到格的开技，保留原有全守局。"),
    "1-7": ("暴君", "莫菲丝 S3 在 F3 朝下。省去开技后仍可守住这批局，观察到的战况只有一种。"),
    "0-4": ("混战", "两条轴都是莫菲丝 S2 单手部署，比较 D5 向右和 F7 向下的结果。"),
    "S2-1": ("迟缓-1", "莫菲丝 S3 在 D7 向右。删去两手开技，保留部署和原有全守局。"),
    "SK-1": ("废墟清剿", "保留莫菲丝 S2 在 E4 向右的部署，减少两手。种子不同，但只观察到一种战况。"),
}


def text_json(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf8")


def rule_text(rule, names):
    if set(rule) != {"all", "delay", "start"}:
        raise ValueError("请先扩展条件说明")
    labels = []
    if rule["start"]:
        labels.append(f"从 F{rule['start']} 起")
    for test in rule["all"]:
        kind = test["type"]
        if kind == "deployable":
            labels.append("该格可部署")
        elif kind == "sp_ready":
            labels.append("技力足够")
        elif kind == "enemy_at":
            labels.append(f"{test['target']} 到 {coord(test['row'], test['col'])}")
        elif kind in ("deployed_once", "deployed"):
            labels.append(names[test["actor"]] + ("已部署过" if kind == "deployed_once" else "在场"))
        else:
            raise ValueError(kind)
    labels.append("同帧执行" if not rule["delay"] else f"{rule['delay']} 帧后执行")
    return "，".join(labels)


def different(q, other):
    """核对完整条件和干员配置，处理同一按钮重复出现的情况。"""
    from collections import Counter

    def actions(data):
        roster = {u["operator_id"]: u for u in data["squad"]}
        for op in data["actions"]:
            assert "start" in op["when"] and "fallback" not in op["when"]
            # 每手都有显式起始条件，没用到名义帧的兜底。
            yield fingerprint([roster[op["operator_id"]], {k: v for k, v in op.items() if k != "frame"}])

    available = Counter(actions(other))
    flags = []
    for key in actions(q):
        flags.append(available[key] <= 0)
        available[key] -= 1
    return flags


def pack_batch(data, other):
    q = data["request"]
    names = data["runs"][0]["field"]["names"]
    roster = {x["operator_id"]: names[x["operator_id"]] + " S" + str(x["skill"]) for x in q["squad"]}
    entries = []
    for i, a in enumerate(q["actions"]):
        kind = KINDS[a["kind"]]
        if a["kind"] == "deploy":
            kind += " " + coord(a["row"], a["col"]) + " 向" + DIRECTIONS[a["direction"]]
        entries.append([roster[a["operator_id"]], kind, rule_text(a["when"], names)])
    outcomes = []
    for r, p in zip(data["runs"], data["pairs"], strict=True):
        assert settled(r) and pair(r) == tuple(p) and not r["rejected"] and not r["pruned"]
        log = {d["index"]: d for d in r["axis_decisions"]}
        frames = []
        for idx in range(len(entries)):
            action = log[idx]
            if action["status"] == "triggered":
                assert action["receipt"] == "已执行"
                frames.append([action["observed"], action["frame"]])
            else:
                assert action["status"] == "waiting" and action["receipt"] is None
                frames.append(None)
        leak = r["first_leak"]
        case = [leak["frame"], leak["name"], leak["instance"], round(leak["hp"], 2)] if leak else None
        outcomes.append(
            [int(clean(r)), r["outcome"] == "win", r["through_frame"], len(r["leaks"]), case, frames]
        )
    assert data["clean_count"] == sum(o[0] for o in outcomes)
    assert data["pass_count"] == sum(o[1] for o in outcomes)
    return dict(
        query=q,
        different=different(q, other),
        entries=entries,
        events=outcomes,
        clean=data["clean_count"],
        passed=data["pass_count"],
        distinct=data["diversity"]["distinct"],
        roster=list(roster.values()),
        version=data["runs"][0]["model_version"],
    )


def compare_record(code, reason, report):
    assert report["purpose"] == "confirmation" and not report["screening"] and not report["reuse"]
    a, b = [report["batches"][k] for k in ("baseline", "retained")]
    assert report["pairs"] == a["pairs"] == b["pairs"] and len(b["pairs"]) == 100
    assert b["clean_count"] == 100 and environment(a["request"]) == environment(b["request"])
    pursuit = []
    for x, y in zip(a["runs"], b["runs"], strict=True):
        leak = x["first_leak"]
        pursuit.append(y["killed_at"].get(leak["instance"]) if leak else None)
    return dict(
        code=code,
        title=LABELS[code][0],
        reason=reason,
        old=pack_batch(a, b["request"]),
        kept=pack_batch(b, a["request"]),
        pairs=a["pairs"],
        pursuit=pursuit,
    )


def collect(code):
    source = HERE / "reports" / code
    report = read_report(source / "confirm.json.gz")
    a, b = [report["batches"][k] for k in ("baseline", "retained")]
    assert a["request"] == read_report(source / "original.json")
    assert b["request"] == read_report(HERE / "axes" / (code + ".json"))
    receipts = read_report(source / "receipts.json.gz")
    for x, y in zip(b["runs"], receipts["runs"], strict=True):
        assert pair(x) == pair(y) and x["replay_sha256"] == y["replay_sha256"]
    return compare_record(code, LABELS[code][1], report)


def h5_trials():
    from paired_delays import conditions

    folder = HERE / "timing/H5-1-follow"
    before = read_report(HERE / "axes/H5-1.json")
    after = read_report(folder / "order.json")
    fresh = read_report(folder / "fresh.json.gz")
    assert fresh["batches"]["baseline"]["request"] == before
    assert fresh["batches"]["retained"]["request"] == after
    normal = compare_record(
        "H5-1",
        "两条 13 手轴都全守。换序后，逻各斯、澄闪先于艾雅法拉落地，位置与开技条件不变。下拉可试晚按。",
        fresh,
    )
    normal.update(trial="正常", label="换序 · 正常按")
    before_set, after_set = conditions(before), conditions(after)
    frozen = read_report(folder / "pressure/frozen.json.gz")
    variants = [normal]
    for case, q in before_set.items():
        report = read_report(folder / f"pressure/{case}.json.gz")
        assert report["pairs"] == frozen["pairs"]
        assert report["batches"]["baseline"]["request"] == q
        assert report["batches"]["retained"]["request"] == after_set[case]
        changes = [
            a["when"]["delay"] - b["when"]["delay"]
            for a, b in zip(q["actions"], before["actions"], strict=True)
        ]
        if case == "witness":
            label = "逻各斯晚 3 帧、圣聆初雪晚 4 帧"
            assert [(i + 1, v) for i, v in enumerate(changes) if v] == [(4, 3), (10, 4)]
        elif case.startswith("hand_10_"):
            label = f"圣聆初雪晚 {changes[9]} 帧"
            assert sum(v != 0 for v in changes) == 1
        else:
            assert case.startswith("mix_")
            label = "交错晚按 " + case.split("_")[1]
        reason = (
            "按原手号依次多等 "
            + "、".join(map(str, changes))
            + " 帧。十种晚按共用同一百对种子，按法之间可对照同一局。"
        )
        item = compare_record("H5-1", reason, report)
        item.update(trial=case, label="换序 · " + label)
        variants.append(item)
    assert len(variants) == 11
    return variants


def html(data, trials):
    template = (HERE / "examples.template").read_text("utf8")
    assert template.count("%%RECORDS%%") == 1
    payload = json.dumps(dict(records=data, trials=trials), separators=(",", ":"), ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    return template.replace("%%RECORDS%%", payload).encode("utf8")


def verify_bundle(path, data, normal):
    with TemporaryDirectory(prefix="术师离线示例 ") as folder, ZipFile(path) as z:
        root = Path(folder).resolve()
        assert not z.testzip() and len(z.namelist()) == len(set(z.namelist()))
        assert all((root / name).resolve().is_relative_to(root) for name in z.namelist())
        digest = z.read("SHA256SUMS.txt").decode("utf8").splitlines()
        assert len(digest) == len(z.namelist()) - 1
        for line in digest:
            signature, name = line.split("  ", 1)
            assert sha256(z.read(name)).hexdigest() == signature
        z.extractall(root)
        for item in data:
            name = item["code"] + ".json"
            _, query, board = import_stage(root / "操作轴" / name, root / "关卡存放器")
            assert fingerprint(prepare_request(query)) == fingerprint(item["kept"]["query"])
            assert len(board.squad_ids) == len(item["kept"]["roster"])
            pairs = sample_pairs(query, "pool", pool=read_report(root / "验收种子" / name))
            assert [list(p) for p in pairs] == item["pairs"]
        folder = root / "换序试验"
        _, query, _ = import_stage(folder / "H5-1-换序.json", root / "关卡存放器")
        assert fingerprint(prepare_request(query)) == fingerprint(normal["kept"]["query"])
        pairs = sample_pairs(query, "pool", pool=read_report(folder / "H5-1-正常百局种子.json"))
        assert [list(p) for p in pairs] == normal["pairs"]


def package(dest, data, page, normal):
    files = {"术师整局对照.html": page, "读我.md": (HERE / "示例包说明.md").read_bytes()}
    for item in data:
        name = item["code"] + ".json"
        files["操作轴/" + name] = text_json(item["kept"]["query"])
        files["验收种子/" + name] = text_json(dict(pairs=item["pairs"]))
    files["换序试验/H5-1-换序.json"] = text_json(normal["kept"]["query"])
    files["换序试验/H5-1-正常百局种子.json"] = text_json(dict(pairs=normal["pairs"]))
    files["SHA256SUMS.txt"] = ("".join(f"{sha256(raw).hexdigest()}  {f}\n" for f, raw in files.items())).encode(
        "utf8"
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        made = Path(tmp) / dest.name
        with ZipFile(made, "w") as z:
            for f, raw in files.items():
                z.writestr(
                    ZipInfo(f, date_time=(2026, 12, 29, 0, 0, 0)),
                    raw,
                    compress_type=ZIP_DEFLATED,
                    compresslevel=9,
                )
        verify_bundle(made, data, normal)
        made.replace(dest)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请开启断言")
    assert set(LABELS) == {f.stem for f in (HERE / "axes").glob("*.json")}
    data = [collect(code) for code in LABELS]
    trials = h5_trials()
    page = html(data, trials)
    target = HERE / "术师整局对照.html"
    if args.check:
        assert target.read_text("utf8").replace("\r\n", "\n") == page.decode("utf8")
    else:
        target.write_bytes(page)
    if args.output:
        if args.output.suffix != ".zip":
            raise ValueError("示例包输出路径须为 .zip")
        package(args.output, data, page, trials[0])
    print("关卡", len(data), "换序条件", len(trials), "轴与百对种子逐项核对通过。")


if __name__ == "__main__":
    main()
