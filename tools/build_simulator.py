"""构建可离线运行的模拟器或包含维护工具的跨机包。"""
import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_TOOLS = (
    "run_caster_model", "run_caster_seeds", "run_caster_timing", "run_opening",
    "caster_damage_benchmark", "caster_damage_stationary", "eval_seeds", "train_pruner",
    "optimize_timeline", "seed_simulation", "verify_seed_snapshots", "light_model",
    "placement_prior", "placement_geometry", "extract_prior_dataset", "diagnose_replay",
    "rolling_checkpoints", "train_prior", "predict_prior", "axis_panel", "axis_document", "axis_native",
    "axis_library", "axis_roster", "axis_roster_ui",
)
PROJECT_DOCUMENTS = (
    "README.md", "AGENTS.md", "协议.md", "进一步开发指示.md", "轻量模仿模型.md", "术师指点.md",
    "docs/跨机接续.md", "docs/机制与版本.md", "docs/复盘来源.md", "docs/调轴面板.md",
)


def package_files(handoff):
    files = {ROOT / name for name in PROJECT_DOCUMENTS}
    files.update(ROOT / "tools/panel_assets" / name for name in ("axis.ico","example.json"))
    for source in (ROOT / "arkengine").glob("*.py"):
        if handoff or source.stem not in ("runtime_data", "public_assets"):
            files.add(source)
    for pattern in ("mechanics/*.zip", "mechanics/*.json", "mechanics/caster_playbook.md",
                    "skills/*/**/*.md", "skills/*/**/*.py", "skills/*/**/*.json", "skills/*/**/*.yaml"):
        files.update(ROOT.glob(pattern))
    # Publish mechanism inputs independently of any player's recorded clear.
    files.update(p for p in (ROOT / "examples").glob("*.json")
                 if p.name != "h5-1-22-two-frame-handoff.json")
    if handoff:
        for pattern in ("tools/*.py", "tools/*.cjs", "tools/vendor/*.py", "tools/vendor/*-LICENSE",
                        "tools/vendor/source.json", "tools/fixtures/recal/*.json", "requirements*.txt"):
            files.update(ROOT.glob(pattern))
    else:
        files.update(ROOT / "tools" / (name + ".py") for name in RUNTIME_TOOLS)
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def build(output, *, handoff=False):
    files = package_files(handoff)
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        with ZipFile(path, "w") as archive:
            hashes = []
            for source in files:
                name = source.relative_to(ROOT).as_posix()
                data = source.read_bytes()
                archive.writestr(ZipInfo(name), data, ZIP_DEFLATED)
                hashes.append(f"{sha256(data).hexdigest()}  {name}")
            title = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
            readme = f"{title}\n解压后在本目录运行。安装与功能见 README.md，跨机说明见 docs/跨机接续.md。\n".encode("utf-8")
            archive.writestr(ZipInfo("README.txt"), readme, ZIP_DEFLATED)
            hashes.append(f"{sha256(readme).hexdigest()}  README.txt")
            manifest = "\n".join(hashes) + "\n"
            archive.writestr(ZipInfo("SHA256SUMS.txt"), manifest.encode("utf-8"), ZIP_DEFLATED)
        path.replace(output)
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", action="store_true", help="包含当前源码、维护工具和项目指令")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    filename = "arkskill-handoff.zip" if args.handoff else "arkskill-simulator.zip"
    dest = args.output or ROOT / "dist" / filename
    build(dest, handoff=args.handoff)
    print(f"{dest}  {dest.stat().st_size:,} 字节")
