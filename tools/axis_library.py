"""可携带的本地关卡库。导入后只编辑库中的副本。"""
from itertools import count
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
import os

from tools.axis_document import editable_document, load_document
from tools.axis_map import read_document


def library_location():
    home = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    return home / "关卡存放器"


def library_files(folder):
    return sorted((p for p in folder.resolve().iterdir() if p.is_file() and p.suffix.lower() in (".json", ".arkmap")),
                  key=lambda p: p.name.casefold())


def import_stage(source, folder):
    source = Path(source).resolve()
    folder = Path(folder).resolve()
    raw = source.read_bytes()
    is_map = source.suffix.lower() == ".arkmap"
    data = editable_document(read_document(source))
    board = load_document(deepcopy(data), source if is_map else None)
    if source.parent == folder:
        return source, data, board
    folder.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=folder, delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(raw)
    try:
        for n in count(1):
            dest = folder / (source.stem + (f" ({n})" if n > 1 else "") + (".arkmap" if is_map else ".json"))
            try:
                # Windows rename and POSIX hard-link both fail if a concurrent import won the name.
                if os.name == "nt":
                    temp.rename(dest)
                else:
                    os.link(temp, dest)
                if is_map:
                    board.pack = dest
                return dest, data, board
            except FileExistsError:
                if dest.is_file() and dest.read_bytes() == raw:
                    if is_map:
                        board.pack = dest
                    return dest, data, board
    finally:
        temp.unlink(missing_ok=True)
