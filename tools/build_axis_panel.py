"""用当前 Windows Python 的 PyInstaller 打包单文件调轴面板。"""
import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from arkengine import __version__

ROOT = Path(__file__).resolve().parents[1]


def build(output):
    if sys.platform != "win32":
        raise SystemExit("Windows exe 需要在 Windows 上构建")
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    assets = ROOT/"tools/panel_assets"
    with TemporaryDirectory(prefix="arkskill-panel-build-") as scratch:
        version=tuple(int(p) for p in __version__.split("."))
        version=(*version,*(0 for _ in range(4-len(version))))
        info=Path(scratch)/"version.txt"
        info.write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={version},prodvers={version},fileType=1),
kids=[StringFileInfo([StringTable('080404B0',[StringStruct('ProductName','arkskill 逐帧调轴'),
StringStruct('FileDescription','arkskill 离线逐帧调轴面板'),StringStruct('FileVersion','{__version__}'),
StringStruct('ProductVersion','{__version__}')])]),VarFileInfo([VarStruct('Translation',[2052,1200])])])""",encoding="utf-8")
        args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                "--noupx", "--log-level", "WARN", "--name", "arkskill-axis-panel",
                "--paths", str(ROOT), "--workpath", str(Path(scratch)/"work"), "--specpath", scratch,
                "--distpath", str(output), "--icon", str(assets/"axis.ico"), "--version-file",str(info),
                "--add-data", f"{assets};tools/panel_assets"]
        for pack in sorted(p for p in (ROOT/"mechanics").iterdir() if p.suffix in (".zip",".json")):
            args.extend(("--add-data", f"{pack};mechanics"))
        for module in ("UnityPy","PIL","numpy","scipy","matplotlib","cv2","pandas","IPython","pytest"):
            args.extend(("--exclude-module", module))
        subprocess.run([*args, str(ROOT/"tools/axis_panel.py")],check=True,cwd=ROOT)
    return output/"arkskill-axis-panel.exe"


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"dist")
    print(build(parser.parse_args().output_dir))
