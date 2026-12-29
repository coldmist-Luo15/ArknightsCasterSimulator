"""按地图、操作轴和种子去重。使用稳定的旁路锁与同目录原子替换。"""
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


def engine_revision():
    overrides = tuple(Path(p).resolve() for p in os.environ.get("ARKNIGHTS_STAGE_DATA", "").split(os.pathsep) if p)
    return _engine_revision(overrides)


def source_digest(path):
    """Git 工作树和源码归档的文本换行可不同。二进制地图和计算包逐字节参与版本。"""
    data = path.read_bytes()
    if path.suffix in (".py", ".json"):
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def source_hashes(root):
    """单文件面板只有打包的模块字节码。构建时按源码运行的相同顺序记下源文件摘要。"""
    return [(p.name, source_digest(p)) for p in sorted((root/"arkengine").glob("*.py"))
            if p.stem not in ("runtime_data", "public_assets")]


@lru_cache(maxsize=4)
def _engine_revision(overrides):
    root=Path(__file__).resolve().parents[1]
    digest=sha256()
    # Source acquisition helpers do not execute during a battle and are absent from the offline zip.
    files = (json.loads((root/"engine-sources.json").read_bytes()) if getattr(sys, "frozen", False)
             else source_hashes(root))
    for name, digest_hex in files:
        digest.update(name.encode()+b"\0")
        digest.update(bytes.fromhex(digest_hex))
    for path in [*sorted([*(root/"mechanics").glob("*.zip"),*(root/"mechanics").glob("*-contracts-V079.json")]),*overrides]:
        digest.update(path.name.encode()+b"\0")
        digest.update(bytes.fromhex(source_digest(path)))
    return digest.hexdigest()


@contextmanager
def locked(path):
    with path.open("a+b") as f:
        if os.name=="nt":
            import msvcrt
            if f.seek(0,2)==0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name=="nt":
                f.seek(0)
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(f,fcntl.LOCK_UN)


def trajectory(row):
    return (row.get("stage_id"),row.get("axis_sha256"),abs(row["battle_random_seed"]),abs(row["map_random_seed"]))


def append_settled(path, rows, stage):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    pending={}
    revisions=set()
    def register(row,existing=False):
        if row.get("stage_id")!=stage or not row.get("axis_sha256"):
            raise ValueError("滚动训练集混入其他关卡或缺失操作轴身份")
        if row.get("outcome") not in ("win","loss") or row.get("pruned") or row.get("scope_status")!="observed" or row.get("final_remaining_hp_ratio") is None:
            if existing:
                raise ValueError("既有滚动文件含未结算或机制范围未确认的样本")
            return
        revisions.add((row.get("engine_revision"),row.get("main_operator")))
        if len(revisions)>1:
            raise ValueError("引擎版本或主干员特征口径已变化，请为新口径建立滚动文件")
        key=(*trajectory(row),row["frame"],row.get("main_operator"))
        if key in pending:
            for field in ("features","feature_names","outcome","final_remaining_hp_ratio","final_leaks"):
                if row[field]!=pending[key][field]:
                    raise ValueError(f"同一关卡、轴、种子和帧产生冲突标签 {key}")
        else:
            pending[key]=row
    with locked(path.with_name(path.name+".lock")):
        if path.exists():
            with path.open(encoding="utf-8-sig") as stream:
                for line in stream:
                    if line.strip():
                        register(json.loads(line),existing=True)
        old=len(pending)
        for row in rows:
            register(row)
        if len(pending)>old or not path.exists():
            tmp=None
            try:
                with NamedTemporaryFile("w",dir=path.parent,encoding="utf-8",delete=False) as out:
                    tmp=Path(out.name)
                    for value in pending.values():
                        out.write(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
                    out.flush()
                    os.fsync(out.fileno())
                tmp.replace(path)
            finally:
                if tmp:
                    tmp.unlink(missing_ok=True)
        return dict(appended=len(pending)-old,total_checkpoints=len(pending),
                    trajectories=len({trajectory(r) for r in pending.values()}))
