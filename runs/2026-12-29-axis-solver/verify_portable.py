"""Windows 上测试本机自行构建的交付包。参数为发行目录与新的结果目录。"""

from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from hashlib import sha256
import os, sys, json, subprocess as sp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from tools.rolling_checkpoints import engine_revision
from tools.axis_revision import solver_revision
from tools.axis_solve import snapshot
from tools.axis_compare import clean, pair, read_report
from tools.eval_seeds import write_json


def read(p):
    return json.loads(p.read_bytes())


def main():
    if not __debug__ or os.name != "nt" or len(sys.argv) != 3:
        raise RuntimeError("请在 Windows 上启用断言，传入本机生成的发行目录和新的输出目录")
    d = ROOT / sys.argv[1]
    folder = (ROOT / sys.argv[2]).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    zpath = d / "arkskill-axis-panel-portable.zip"
    assert sha256(zpath.read_bytes()).hexdigest() == zpath.with_suffix(".zip.sha256").read_text().split()[0]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "ARKNIGHTS"))}
    env["PYTHONIOENCODING"] = "utf-8"
    with TemporaryDirectory(prefix="术师便携验证 ") as temp, ZipFile(zpath) as z:
        workspace = Path(temp).resolve()
        assert not z.testzip() and all(
            (workspace / f).resolve().is_relative_to(workspace) for f in z.namelist()
        )
        checks = z.read("SHA256SUMS.txt").decode().splitlines()
        assert len(checks) == len(z.namelist()) - 1 and len(set(z.namelist())) == len(z.namelist())
        for line in checks:
            h, k = line.split("  ", 1)
            assert sha256(z.read(k)).hexdigest() == h and (d / k).read_bytes() == z.read(k)
        z.extractall(workspace)
        exe = workspace / "arkskill-axis-panel.exe"
        print("verify zip", len(checks), flush=True)

        def run(cmd, cwd=workspace, limit=720):
            p = sp.run(
                list(map(str, cmd)),
                cwd=cwd,
                env=env,
                timeout=limit,
                capture_output=True,
                creationflags=sp.CREATE_NO_WINDOW,
            )
            if p.returncode:
                print(p.stdout[-420:], p.stderr[-1200:], flush=True)
                p.check_returncode()

        # 同一批种子和请求，先进入打包后的调轴程序，再在仓库内独立核对。
        common = [
            "--stage",
            "main_00-04",
            "--trials",
            1,
            "--rounds",
            1,
            "--budget",
            4,
            "--workers",
            2,
            "--base",
            730525,
        ]
        run([exe, "--solve", *common, "--output-dir", folder / "便携从图"])
        run(
            [sys.executable, "-S", "-m", "tools.axis_solve", *common, "--output-dir", folder / "源码从图"], ROOT
        )

        def validate(a, b):
            x = read(a / "search.json")
            y = read(b / "search.json")
            assert x["engine_revision"] == y["engine_revision"] == engine_revision()
            assert x["solver_revision"] == y["solver_revision"] == solver_revision()
            assert x["versions"].keys() == y["versions"].keys()
            for v in x["versions"]:
                assert read(a / v / "retained.json") == read(b / v / "retained.json")
                for step in (b / v).glob("step-*/result.json"):
                    py = read(step)
                    win = read(a / step.relative_to(b))
                    assert py["pairs"] == win["pairs"] and py["completed"] == win["completed"]
                    for key in py["batches"]:
                        assert snapshot(py["batches"][key]["runs"]) == snapshot(win["batches"][key]["runs"])
            return x

        x = validate(folder / "便携从图", folder / "源码从图")
        print("stage", [(k, v["status"]) for k, v in x["versions"].items()], flush=True)
        axis = workspace / "单人接手.json"
        axis.write_bytes((ROOT / "runs/2026-12-29-axis-solver/axes/SK-3.json").read_bytes())
        common = [
            "--request",
            axis,
            "--trials",
            1,
            "--rounds",
            0,
            "--budget",
            1,
            "--workers",
            2,
            "--base",
            744331,
            "--challenge",
            2,
            "--mixed-delays",
            1,
            3,
            "--isolate-mixed",
            6,
            "--confirm",
            3,
            "--confirm-base",
            744729,
        ]
        run([exe, "--solve", *common, "--output-dir", folder / "便携全程"])
        run(
            [sys.executable, "-S", "-m", "tools.axis_solve", *common, "--output-dir", folder / "源码全程"], ROOT
        )
        x = validate(folder / "便携全程", folder / "源码全程")
        v = x["versions"]["V080"]
        assert v["confirmation"]["clean"] == 3 and v["mixed"]["complete"] == 3
        print("confirmed", v["confirmation"]["clean"], flush=True)
        for name in ("便携全程", "源码全程"):
            root = folder / name / "V080"
            for path in root.rglob("result.json"):
                if not name.startswith("便携"):
                    continue
                other = folder / "源码全程" / "V080" / path.relative_to(root)
                a, b = read(path), read(other)
                for k in a["batches"]:
                    assert snapshot(a["batches"][k]["runs"]) == snapshot(b["batches"][k]["runs"])
        run(
            [
                exe,
                "--simulate",
                axis,
                "--workers",
                2,
                "--trials",
                3,
                "--base",
                744729,
                "--output",
                folder / "模拟.json",
            ]
        )
        r = read(folder / "模拟.json")
        assert r["engine_revision"] == engine_revision() and r["pass_count"] == 3
        run(
            [
                exe,
                "--plan",
                "--request",
                "1-9-异客练习.json",
                "--trials",
                2,
                "--base",
                6139,
                "--workers",
                2,
                "--evaluate",
                "--output-dir",
                folder / "练习",
            ]
        )
        test = read(folder / "练习/comparison.json")
        assert (
            test["engine_revision"] == engine_revision()
            and test["comparisons"]["rotate"]["clean"]["rescued"] == 2
        )
        # 逐图取首个救回局，若无则用第一局。用示例包内的正式轴和种子表核对便携入口。
        bundle = d / "arkskill-caster-examples.zip"
        sample = workspace / "术师验收样本"
        with ZipFile(bundle) as examples:
            assert not examples.testzip()
            assert all((sample / f).resolve().is_relative_to(sample) for f in examples.namelist())
            checks = examples.read("SHA256SUMS.txt").decode().splitlines()
            assert len(checks) == len(examples.namelist()) - 1
            for line in checks:
                h, k = line.split("  ", 1)
                assert sha256(examples.read(k)).hexdigest() == h
            examples.extractall(sample)
        files = sorted((sample / "操作轴").glob("*.json"))
        assert len(files) == 15

        def check(f, pairs, report, i, label="retained"):
            new = report["batches"][label]
            assert read(f) == new["request"] and pairs == report["pairs"]
            path = folder / ("选局-" + f.name)
            write_json(path, {"pairs": [pairs[i]]})
            result = folder / ("实收-" + f.name)
            run([exe, "--simulate", f, "--pool", path, "--workers", 1, "--output", result])
            observed = read(result)
            assert observed["engine_revision"] == engine_revision()
            assert observed["request_sha256"] == new["request_sha256"]
            assert observed["pairs"] == [pairs[i]] and len(observed["runs"]) == 1
            a, b = observed["runs"][0], new["runs"][i]
            assert clean(a) == clean(b) and pair(a) == pair(b)
            for key in (
                "outcome",
                "through_frame",
                "remaining_life",
                "leaks",
                "rejected",
                "axis_decisions",
                "hud_count",
                "model_version",
                "scope_status",
                "first_leak",
                "kills",
            ):
                assert a[key] == b[key], (f.name, i + 1, key)
            # 快速批跑只输出首漏等摘要，逐只击杀帧从 --plan 的原始开发回放核对。
            seeded = folder / ("开局-" + f.name)
            write_json(
                seeded, dict(new["request"], battle_random_seed=pairs[i][0], map_random_seed=pairs[i][1])
            )
            target = folder / ("核对-" + f.stem)
            run([exe, "--plan", "--request", seeded, "--workers", 1, "--output-dir", target])
            full = read(target / "original.json")
            assert full["pairs"] == [pairs[i]] and len(full["runs"]) == 1
            for key in ("axis_decisions", "killed_at", "first_leak", "through_frame", "outcome"):
                assert full["runs"][0][key] == b[key], (f.name, i + 1, key)
            print(f.stem, i + 1, "OK", flush=True)

        for f in files:
            report = read_report(HERE / "reports" / f.stem / "confirm.json.gz")
            old = report["batches"]["baseline"]
            i = next((j for j, r in enumerate(old["runs"]) if not clean(r)), 0)
            check(f, read(sample / "验收种子" / f.name)["pairs"], report, i)

        extra = sample / "换序试验"
        follow = HERE / "timing/H5-1-follow"
        check(
            extra / "H5-1-换序.json",
            read(extra / "H5-1-正常百局种子.json")["pairs"],
            read_report(follow / "fresh.json.gz"),
            0,
        )
        page = (sample / "术师整局对照.html").read_text("utf8")
        cases = json.loads(
            page.split('<script id="evidence" type="application/json">', 1)[1].split("</script>", 1)[0]
        )["trials"]
        assert len(cases) == 11 and cases[0]["trial"] == "正常"
        assert read(extra / "H5-1-换序.json") == cases[0]["kept"]["query"]
        for case in cases[1:]:
            # 确认网页可导出的条件与正式入口的实收、同敌人首漏与死亡帧一致。
            key = case["trial"]
            assert key in {"witness", "hand_10_5", "hand_10_6", *(f"mix_{n}" for n in range(1, 8))}
            report = read_report(follow / "pressure" / (key + ".json.gz"))
            for side, label in (("old", "baseline"), ("kept", "retained")):
                axis = extra / f"H5-1-{key}-{side}.json"
                write_json(axis, case[side]["query"])
                check(axis, case["pairs"], report, 11, label)
        print("passed", engine_revision(), solver_revision(), flush=True)


if __name__ == "__main__":
    main()
