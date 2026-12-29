"""从冻结的跨图结果生成离线复盘页，可选附带 F6 能读的原报告。"""

import argparse
from collections import Counter
from hashlib import sha256
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import json

from holdout import FOLDER, HERE, freeze, read_report, stream_key
from verify_holdout import check
from tools.axis_compare import clean, settled
from tools.axis_document import KINDS, DIRECTIONS, coord
from tools.axis_history import cases


def labels(batch):
    names = batch["runs"][0]["field"]["names"]
    skills = {p["operator_id"]: p["skill"] for p in batch["request"]["squad"]}
    result = []
    for op in batch["request"]["actions"]:
        name = names[op["operator_id"]]
        kind = KINDS[op["kind"]]
        if op["kind"] == "deploy":
            kind += " " + coord(op["row"], op["col"]) + " 向" + DIRECTIONS[op["direction"]]
        result.append(f"{name} S{skills[op['operator_id']]} · {kind}")
    return result


def side(batch, other):
    names = batch["runs"][0]["field"]["names"]
    title = labels(batch)
    rows = []
    for i, r in enumerate(batch["runs"]):
        actions = []
        indexed = {x["index"]: x for x in r["axis_decisions"]}
        assert len(indexed) == len(title)
        for j in range(len(title)):
            x = indexed[j]
            assert x["status"] in ("triggered", "waiting", "skipped")
            actions.append([x.get("observed"), x.get("frame"), x["status"], x.get("receipt")])
        rejects = [
            [x["frame"], names.get(x.get("operator_id"), x.get("operator_id")), x["reason"]]
            for x in r["rejected"]
        ]
        leak = r["first_leak"]
        if leak:
            leak = [leak["name"], leak["instance"], leak.get("route"), leak["frame"], round(leak["hp"], 2)]
        peers = other["runs"][i]["first_leak"] if other else None
        kill = r["killed_at"].get(peers["instance"]) if peers else None
        rows.append(
            dict(
                ok=clean(r),
                win=r["outcome"] == "win",
                known=settled(r),
                unknown=r.get("unconfirmed", []),
                rejects=rejects,
                leak=leak,
                leaks=len(r["leaks"]),
                end=r["through_frame"],
                count=len(r["killed_at"]),
                kill=kill,
                actions=actions,
            )
        )
    return dict(request=batch["request"], names=title, rows=rows)


def describe(code, plan, root):
    record = plan["groups"][code]
    stats, diff = check(code, record, root, plan["engine"], False)
    study = read_report(root / code / "runs.json.gz")
    a = study["batches"]["baseline"]
    b = study["batches"].get("retained")
    # 仅调用历史导入的取样逻辑，既不修改轴也不把旧成绩作为新局成绩。
    picks = {}
    reason = ""
    for key, batch in (("a", a), ("b", b)):
        if batch is None:
            continue
        starts = {record["version"]: [("current", batch["request"], "")]}
        try:
            result = cases([study], starts, None, [], 4)
        except ValueError as error:
            reason = str(error)
            picks[key] = []
        else:
            assert set(map(stream_key, record["pairs"])) == set(map(tuple, result["retired"]))
            picks[key] = [c["index"] for c in result["selected"]]
            for c in result["selected"]:
                assert c["pair"] == record["pairs"][c["index"] - 1]
    if code == "CV-EX-5":
        assert picks["b"][0] == 81
    raw = (HERE / "stages" / code / "search_log.md").read_text("utf8")
    title = next(
        s.removeprefix("## " + code + " ").removesuffix(" 的战前计划")
        for s in raw.splitlines()
        if s.startswith("## " + code + " ") and s.endswith(" 的战前计划")
    )
    base = side(a, b)
    trial = side(b, a) if b else None

    def bucket(i):
        x = base["rows"][i]
        y = trial["rows"][i] if trial else None
        if not x["known"] or (y and not y["known"]):
            return "unknown"
        if not y:
            return "safe" if x["ok"] else "miss"
        if x["ok"] != y["ok"]:
            return "gain" if y["ok"] else "loss"
        return "safe" if x["ok"] else "miss"

    groups = [bucket(i) for i in range(100)]
    if b:
        numbers = Counter(groups)
        assert [numbers[k] for k in ("gain", "loss", "unknown")] == [
            diff[k] for k in ("rescued", "harmed", "unverified")
        ]
    ok = stats["baseline"]["clean"]
    # 等可能无放回抽取。这是对已知百局的精确计数，不能外推实机或未见种子。
    subset = [(n, round(100 * comb(ok, n) / comb(100, n), 2)) for n in (4, 8, 12, 20, 30, 50)]
    return dict(
        code=code,
        title=title,
        version=record["version"],
        pairs=record["pairs"],
        a=base,
        b=trial,
        stats=stats,
        groups=groups,
        picks=picks,
        disabled=reason,
        subset=subset,
    )


def archive(path, page, root, records):
    if path.suffix != ".zip":
        raise ValueError("请给出 .zip 路径")
    files = {"百局复查.html": page, "读我.md": (HERE / "复查说明.md").read_bytes()}
    for r in records:
        code = r["code"]
        for key in ("direct.json", "runs.json.gz"):
            name = f"{code}/{key}"
            files[name] = (root / name).read_bytes()
    files["SHA256SUMS.txt"] = "".join(
        f"{sha256(raw).hexdigest()}  {key}\n" for key, raw in files.items()
    ).encode("utf8")
    path.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        dest = Path(tmp) / path.name
        with ZipFile(dest, "w") as z:
            for k, content in files.items():
                z.writestr(
                    ZipInfo(k, date_time=(2026, 12, 29, 0, 0, 0)),
                    content,
                    compress_type=ZIP_DEFLATED,
                    compresslevel=9,
                )
        with ZipFile(dest) as z:
            assert not z.testzip() and set(z.namelist()) == files.keys()
            for k, content in files.items():
                assert z.read(k) == content
        dest.replace(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    plan = freeze()
    assert plan == read_report(FOLDER / "frozen.json.gz")
    records = [describe(code, plan, FOLDER) for code in sorted(plan["groups"])]
    page = build(records)
    target = FOLDER / "百局复查.html"
    if args.check:
        assert target.read_text("utf8") == page.decode("utf8")
    else:
        target.write_bytes(page)
    print("地图", len(records), "双轴", sum(bool(r["b"]) for r in records))
    print(
        "可供 F6 复查的反例",
        sum(len(r["picks"]["a"]) for r in records),
        "不可导入",
        [r["code"] for r in records if r["disabled"]],
    )
    if args.output:
        archive(args.output, page, FOLDER, records)


def build(records):
    template = (HERE / "holdout.template").read_text("utf8")
    assert template.count("%%RECORDS%%") == 1
    raw = json.dumps(records, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("%%RECORDS%%", raw).encode("utf8")


if __name__ == "__main__":
    main()
