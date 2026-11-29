"""Export serialized battle configuration, not rendered assets or game execution."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import UnityPy
from UnityPy.enums import CompressionFlags
from UnityPy.helpers import CompressionHelper
from vendor.lz4ak import decompress_lz4ak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    src, out = Path(args.input).resolve(), Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    types = {"MonoBehaviour", "MonoScript", "GameObject", "Transform", "TimeManager",
             "PhysicsManager", "Physics2DSettings", "SphereCollider", "BoxCollider",
             "CapsuleCollider", "CircleCollider2D", "BoxCollider2D", "Rigidbody",
             "Rigidbody2D", "AssetBundle"}
    report = {"unitypy_version": UnityPy.__version__, "input": str(src),
              "compression": "LZ4AK via Ark-Unpacker BSD-3-Clause; tools/vendor/source.json",
              "scope": "serialized values; not runtime behavior verification", "files": []}
    paths = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
    for i, path in enumerate(paths):
        item = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "export": f"{i:03d}-{path.name}.jsonl", "errors": []}
        report["files"].append(item)
        counts = Counter()
        try:
            env = UnityPy.load(str(path))
            with (out / item["export"]).open("x", encoding="utf-8") as f:
                for obj in env.objects:
                    counts[obj.type.name] += 1
                    if obj.type.name not in types:
                        continue
                    try:
                        tree = obj.read_typetree()
                        record = {"asset": obj.assets_file.name, "path_id": obj.path_id,
                                  "type": obj.type.name, "tree": tree}
                        f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    except Exception as error:
                        item["errors"].append({"path_id": obj.path_id, "type": obj.type.name,
                                               "error": str(error)})
            item["types"] = dict(counts)
        except Exception as error:
            item["load_error"] = str(error)
        print(json.dumps({"file": path.name, "types": dict(counts),
                          "errors": len(item["errors"]), "load_error": item.get("load_error")}), flush=True)
        (out / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
