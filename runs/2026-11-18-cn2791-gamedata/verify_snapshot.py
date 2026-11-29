"""Materialize the pinned CN subtree and verify both the archive and local files."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

root = Path(__file__).resolve().parent
commit = "7e560050b03c34661db1d322d008733072352b2a"
api = "https://api.github.com/repos/Kengxxiao/ArknightsGameData"
archive_url = f"https://codeload.github.com/Kengxxiao/ArknightsGameData/tar.gz/{commit}"
archive = root / "pinned-source.tar.gz"


def read(name):
    return json.loads((root / name).read_bytes())


def digest(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


commit_record = read("../2026-11-17-phase1/github-current-ref/response.json")
repo_tree = read("root-tree.json")
cn_tree = read("cn-tree.json")
subtree = read("gamedata-tree-compressed.json")
assert commit_record["sha"] == commit
assert commit_record["commit"]["tree"]["sha"] == repo_tree["sha"]
assert not any(item["truncated"] for item in (repo_tree, cn_tree, subtree))
assert next(i for i in repo_tree["tree"] if i["path"] == "zh_CN")["sha"] == cn_tree["sha"]
assert next(i for i in cn_tree["tree"] if i["path"] == "gamedata")["sha"] == subtree["sha"]

expected = {"zh_CN/gamedata/" + i["path"]: i for i in subtree["tree"] if i["type"] == "blob"}
resource_map = next(i for i in cn_tree["tree"] if i["path"] == "resource_manifest_idx.json")
expected["zh_CN/" + resource_map["path"]] = resource_map
assert all(i["mode"] == "100644" for i in expected.values())
assert len(expected) == len(set(p.casefold() for p in expected))
assert sum(i["size"] for i in expected.values()) < 15_000_000_000
known = {}
prefix = f"ArknightsGameData-{commit}/"
with tarfile.open(archive, "r|gz") as tar:
    for entry in tar:
        if entry.isdir():
            continue
        if not entry.name.startswith(prefix):
            raise ValueError(entry.name)
        key = entry.name.removeprefix(prefix)
        if not key.startswith("zh_CN/"):
            continue
        safe = PurePosixPath(key)
        if safe.is_absolute() or ".." in safe.parts or "\\" in key or ":" in key:
            raise ValueError(key)
        meta = expected[key]
        if key in known or not entry.isfile() or entry.size != meta["size"]:
            raise ValueError(key)
        content = tar.extractfile(entry).read()
        oid = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        if oid != meta["sha"]:
            raise ValueError(f"blob mismatch for {key}")
        sha256 = hashlib.sha256(content).hexdigest()
        dest = root.joinpath(*safe.parts)
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as out:
                out.write(content)
        if digest(dest) != sha256:
            raise ValueError(f"local file mismatch for {key}")
        known[key] = {"path": key, "bytes": len(content), "git_blob": oid, "sha256": sha256}

if known.keys() != expected.keys():
    raise ValueError(f"Missing {len(expected.keys() - known.keys())} files")
local = {p.relative_to(root).as_posix() for p in (root / "zh_CN").rglob("*") if p.is_file()}
if local != expected.keys():
    raise ValueError("Missing or additional extracted files")
index = root / "files.jsonl"
with index.open("w", encoding="utf-8", newline="\n") as out:
    for key in sorted(known):
        out.write(json.dumps(known[key], ensure_ascii=False) + "\n")

counts = Counter()
sizes = Counter()
for key, item in known.items():
    if key.startswith("zh_CN/gamedata/"):
        group = key.split("/")[2]
        counts[group] += 1
        sizes[group] += item["bytes"]
metadata = {
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "source": "Kengxxiao/ArknightsGameData community CN data export",
    "commit": commit,
    "version_label_in_commit": commit_record["commit"]["message"],
    "gamedata_tree": subtree["sha"],
    "gamedata_tree_api": f"{api}/git/trees/{subtree['sha']}?recursive=1",
    "archive": {"url": archive_url, "path": archive.name, "bytes": archive.stat().st_size, "sha256": digest(archive)},
    "index": {"path": index.name, "sha256": digest(index)},
    "subtrees": {group: {"files": counts[group], "bytes": sizes[group]} for group in sorted(counts)},
    "gamedata_files": sum(counts.values()),
    "gamedata_bytes": sum(sizes.values()),
    "adjacent_resource_index": known["zh_CN/resource_manifest_idx.json"],
    "verified": "All expected files by Git blob OID and size, local reread by SHA-256, exact local path set.",
}
(root / "manifest.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(metadata, ensure_ascii=False, indent=2))
