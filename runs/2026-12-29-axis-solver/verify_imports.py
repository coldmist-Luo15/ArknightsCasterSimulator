"""核对跨局诊断是否只带回种子。可同时调用源码及本机自行构建的便携程序。"""

import argparse
from pathlib import Path
import subprocess
import sys

from holdout import FOLDER, HERE, archive, read_report, engine_revision, solver_revision
from tools.axis_history import cases
from tools.axis_native import combat_version
from tools.axis_solve import snapshot
from tools.eval_seeds import fingerprint, stream_key

PLANS = [
    ("CV-EX-8", "baseline", 751801, [3, 1, 2, 4]),
    ("CV-EX-5", "retained", 751802, [81, 7, 3, 6]),
    ("H5-1", "baseline", 751803, [2, 5, 3, 7]),
]


def inspect(code, side, base, wanted, workspace, exe):
    saved = FOLDER / code / "runs.json.gz"
    study = read_report(saved)
    batch = study["batches"][side]
    q = batch["request"]
    version = combat_version(q)
    history = cases([study], {version: [("test", q)]}, None, [], 4)
    assert len(history["retired"]) == 100
    assert set(map(tuple, history["retired"])) == set(map(stream_key, study["pairs"]))
    assert [v["index"] for v in history["selected"]] == wanted
    if code == "CV-EX-5":
        assert history["selected"][0]["regression"]
    prior = [batch["runs"][i - 1] for i in wanted]
    proof = HERE / "imported" / code
    if workspace:
        path = workspace / code
        path.mkdir(parents=True, exist_ok=False)
        from tools.eval_seeds import write_json

        write_json(path / "axis.json", q)
        results = {}
        for label, cmd in (
            ("source", [sys.executable, "-S", "-m", "tools.axis_solve"]),
            ("win", [str(exe), "--solve"]),
        ):
            out = path / label
            p = subprocess.run(
                [
                    *cmd,
                    "--request",
                    str(path / "axis.json"),
                    "--counterexamples",
                    str(saved),
                    "--budget",
                    "1",
                    "--rounds",
                    "0",
                    "--trials",
                    "1",
                    "--case-limit",
                    "4",
                    "--base",
                    str(base),
                    "--workers",
                    "2",
                    "--output-dir",
                    str(out),
                ],
                capture_output=True,
                timeout=540,
                cwd=HERE.parents[1],
            )
            if p.returncode not in (0, 1):
                raise RuntimeError((p.returncode, p.stderr[-500:]))
            info = read_report(out / "search.json")
            detail = read_report(out / version / "step-00/result.json")
            assert info["solver_revision"] == solver_revision() and info["engine_revision"] == engine_revision()
            assert fingerprint(info["history"]) == fingerprint(history)
            status = info["versions"][version]["status"]
            assert (p.returncode == 1) == (status == "pending")
            assert list(detail["batches"]) == ["baseline"]
            measured = detail["batches"]["baseline"]
            assert measured["request"] == q and measured["pairs"] == info["pairs"]
            assert snapshot(measured["runs"][1:]) == snapshot(prior)
            archive(path / (label + ".json.gz"), detail)
            results[label] = dict(
                status=status,
                solver=info["solver_revision"],
                engine=info["engine_revision"],
                history=history,
                pairs=info["pairs"],
                digest=snapshot(measured["runs"]),
            )
        assert results["source"] == results["win"]
        archive(path / "proof.json.gz", results)
        proof = path
    logs = read_report(proof / "proof.json.gz")
    assert logs["source"] == logs["win"]
    for label, log in logs.items():
        detail = read_report(proof / (label + ".json.gz"))
        assert list(detail["batches"]) == ["baseline"]
        measured = detail["batches"]["baseline"]
        assert fingerprint(log["history"]) == fingerprint(history) and len(log["pairs"]) == 5
        assert measured["request"] == q and measured["pairs"] == log["pairs"]
        assert log["pairs"][1:] == [a["pair"] for a in history["selected"]]
        assert log["engine"] == study["engine_revision"] == detail["engine_revision"]
        assert log["solver"] == read_report(HERE / "freeze-grid-history.json")["solver"]
        assert snapshot(measured["runs"]) == log["digest"] and snapshot(measured["runs"][1:]) == snapshot(prior)
    print(code, side, wanted, logs["source"]["status"], logs["source"]["digest"][:12], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--exe", type=Path)
    a = p.parse_args()
    if not __debug__ or bool(a.out) != bool(a.exe):
        raise RuntimeError("请启用断言，重算时需同时提供新的输出路径与本机生成的便携程序")
    if a.out:
        a.out = a.out.resolve()
        a.out.mkdir(parents=True, exist_ok=False)
        a.exe = a.exe.resolve()
    for row in PLANS:
        inspect(*row, a.out, a.exe)
    for code, side, i in [
        ("CV-EX-5", "baseline", 81),
        ("CV-EX-5", "retained", 81),
        *(("CV-EX-8", "baseline", n) for n in (3, 9, 46)),
    ]:
        name = side + "-81" if code == "CV-EX-5" else f"input-{i}"
        report = read_report(HERE / "imported" / code / (name + ".json.gz"))
        saved = read_report(FOLDER / code / "runs.json.gz")["batches"][side]["runs"][i - 1]
        assert fingerprint(report) == saved["replay_sha256"]


if __name__ == "__main__":
    main()
