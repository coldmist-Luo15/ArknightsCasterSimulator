"""构建单文件调轴面板，以及携带独立示例地图与 AI 制图资料的便携版。"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory, NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from arkengine import __version__
from tools.axis_map import write_map, write_toolkit
from tools.rolling_checkpoints import source_hashes
from tools.axis_revision import solver_sources

ROOT = Path(__file__).resolve().parents[1]


def distribute(output):
    """只收录本次构建的文件，不把同目录的关卡库、测试报告或用户操作轴带进压缩包。"""
    kit = output / "AI制图"
    data = kit / "已有地图数据"
    data.mkdir(exist_ok=True, parents=True)
    exe = output / "arkskill-axis-panel.exe"
    sample = output / "示例地图.arkmap"
    write_map(sample, ROOT/"mechanics/stages-arclight-V079.zip",
              json.loads((ROOT/"examples/axis-arclight.json").read_bytes()))
    sources = {kit/"axis_map.py": ROOT/"tools/axis_map.py",
               kit/"axis-arclight.json": ROOT/"examples/axis-arclight.json",
               kit/"生成调轴地图.md": ROOT/"prompts/生成调轴地图.md",
               kit/"练习场.json": ROOT/"tools/panel_assets/example.json",
               output/"1-9-异客练习.json": ROOT/"examples/axis-plan-1-9.json",
               output/"自动打图.md": ROOT/"docs/自动打图.md",
               output/"调轴面板.md": ROOT/"docs/调轴面板.md"}
    for pack in sorted((ROOT/"mechanics").glob("stages-*.zip")):
        sources[data/pack.name] = pack
    for target, src in sources.items():
        copyfile(src, target)
    write_toolkit(output/"arkskill-map-kit.zip", ROOT)
    archive = exe.with_name(exe.stem + "-portable.zip")
    with NamedTemporaryFile(dir=output, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        hashes = []
        with ZipFile(temp, "w") as z:
            for src in (exe, sample, *sources):
                name = src.relative_to(output).as_posix()
                raw = src.read_bytes()
                hashes.append(f"{sha256(raw).hexdigest()}  {name}")
                z.writestr(ZipInfo(name), raw, ZIP_DEFLATED)
            z.writestr(ZipInfo("SHA256SUMS.txt"), ("\n".join(hashes)+"\n").encode("utf-8"), ZIP_DEFLATED)
        temp.replace(archive)
        archive.with_suffix(".zip.sha256").write_text(
            f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n", encoding="utf-8")
    finally:
        temp.unlink(missing_ok=True)
    return archive


def build(output):
    if sys.platform != "win32":
        raise SystemExit("Windows exe 需要在 Windows 上构建")
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    assets = ROOT/"tools/panel_assets"
    with TemporaryDirectory(prefix="arkskill-panel-build-") as scratch:
        source_manifest = Path(scratch)/"engine-sources.json"
        source_manifest.write_text(json.dumps(source_hashes(ROOT)), encoding="utf-8")
        solver_manifest = Path(scratch)/"solver-sources.json"
        solver_manifest.write_text(json.dumps(solver_sources(ROOT)),encoding="utf-8")
        version=tuple(int(p) for p in __version__.split("."))
        version=(*version,*(0 for _ in range(4-len(version))))
        info=Path(scratch)/"version.txt"
        info.write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={version},prodvers={version},fileType=1),
kids=[StringFileInfo([StringTable('080404B0',[StringStruct('ProductName','arkskill 逐帧调轴'),
StringStruct('FileDescription','arkskill 逐帧调轴与整局模拟'),StringStruct('FileVersion','{__version__}'),
StringStruct('ProductVersion','{__version__}')])]),VarFileInfo([VarStruct('Translation',[2052,1200])])])""",encoding="utf-8")
        args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                "--noupx", "--log-level", "WARN", "--name", "arkskill-axis-panel",
                "--paths", str(ROOT/"skills/arknights-timeline/scripts"), "--add-data", f"{solver_manifest};.",
                "--paths", str(ROOT), "--workpath", str(Path(scratch)/"work"), "--specpath", scratch,
                "--distpath", str(output), "--icon", str(assets/"axis.ico"), "--version-file",str(info),
                "--add-data", f"{assets};tools/panel_assets", "--add-data", f"{source_manifest};."]
        for relative in ("examples/axis-arclight.json", "prompts/生成调轴地图.md", "tools/axis_map.py"):
            args.extend(("--add-data", f"{ROOT/relative};{Path(relative).parent}"))
        for pack in sorted(p for p in (ROOT/"mechanics").iterdir() if p.suffix in (".zip",".json")):
            args.extend(("--add-data", f"{pack};mechanics"))
        for module in ("UnityPy","PIL","numpy","scipy","matplotlib","cv2","pandas","IPython","pytest"):
            args.extend(("--exclude-module", module))
        subprocess.run([*args, str(ROOT/"tools/axis_panel.py")],check=True,cwd=ROOT)
    print(distribute(output))
    return output/"arkskill-axis-panel.exe"


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"dist")
    print(build(parser.parse_args().output_dir))
