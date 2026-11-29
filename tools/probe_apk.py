"""Inspect an official APK by HTTP ranges; extract selected ZIP entries with CRC checks."""
import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.request import Request, urlopen
import zipfile


class RemoteFile(io.RawIOBase):
    def __init__(self, url):
        super().__init__()
        with urlopen(Request(url, headers={"Accept-Encoding": "identity"}), timeout=40) as r:
            self.url = r.url
            self.size = int(r.headers["Content-Length"])
            self.etag = r.headers.get("ETag")
        self.position = 0
        self.blocks = OrderedDict()
        self.requests = []
        self.block_size = 1024 * 1024

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        point = offset if whence == 0 else (self.position if whence == 1 else self.size) + offset
        if point < 0:
            raise ValueError("Negative seek")
        self.position = point
        return point

    def block(self, number):
        if number in self.blocks:
            self.blocks.move_to_end(number)
            return self.blocks[number]
        start = number * self.block_size
        end = min(self.size, start + self.block_size) - 1
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        if self.etag:
            headers["If-Match"] = self.etag
        with urlopen(Request(self.url, headers=headers), timeout=40) as r:
            if r.status != 206 or r.headers.get("Content-Range") != f"bytes {start}-{end}/{self.size}":
                raise ValueError("Server did not honor the requested byte range")
            if self.etag and r.headers.get("ETag") != self.etag:
                raise ValueError("Remote package changed during inspection")
            data = r.read(end - start + 2)
        if len(data) != end - start + 1:
            raise ValueError("Incomplete range response")
        self.requests.append({"start": start, "end": end, "sha256": hashlib.sha256(data).hexdigest()})
        self.blocks[number] = data
        if len(self.blocks) > 4:
            self.blocks.popitem(last=False)
        return data

    def read(self, size=-1):
        size = self.size - self.position if size < 0 else min(size, self.size - self.position)
        if size > 128 * 1024 * 1024:
            raise ValueError("Large unbounded read refused; stream the entry")
        chunks = []
        while size > 0:
            number, offset = divmod(self.position, self.block_size)
            data = self.block(number)[offset:offset + size]
            chunks.append(data)
            self.position += len(data)
            size -= len(data)
        return b"".join(chunks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="https://ak.hypergryph.com/downloads/android_lastest")
    parser.add_argument("--out", required=True)
    parser.add_argument("--extract", action="append", default=[], help="Regex matching internal ZIP paths")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    report = {"source_url": args.url, "retrieved_at": datetime.now(timezone.utc).isoformat(),
              "full_package_sha256": None, "scope": "remote ZIP index and selected entries only", "extracted": []}
    remote = None
    try:
        remote = RemoteFile(args.url)
        report.update(resolved_url=remote.url, package_bytes=remote.size, etag=remote.etag)
        with zipfile.ZipFile(remote) as archive:
            entries = [{"path": e.filename, "size": e.file_size, "compressed_size": e.compress_size,
                        "crc32": f"{e.CRC:08x}"} for e in archive.infolist()]
            (out / "entries.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
            report["entry_count"] = len(entries)
            for entry in archive.infolist():
                if entry.is_dir() or not any(re.search(p, entry.filename) for p in args.extract):
                    continue
                path = PurePosixPath(entry.filename)
                if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename:
                    raise ValueError("Unsafe archive path: " + entry.filename)
                if entry.file_size > 512 * 1024 * 1024:
                    raise ValueError("Selected entry exceeds extraction limit: " + entry.filename)
                target = out / "extracted" / Path(*path.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                total = 0
                with archive.open(entry) as src, target.open("xb") as dst:
                    while block := src.read(1024 * 1024):
                        total += len(block)
                        if total > entry.file_size:
                            raise ValueError("Entry expanded beyond declared size")
                        digest.update(block)
                        dst.write(block)
                if total != entry.file_size:
                    raise ValueError("Incomplete entry")
                report["extracted"].append({"path": entry.filename, "bytes": total,
                                             "sha256": digest.hexdigest(), "crc32_verified": True})
                print("EXTRACTED", entry.filename, total, flush=True)
        report["status"] = "indexed_and_selected_entries_verified"
    except Exception as error:
        report.update(status="failed", error=str(error))
        raise
    finally:
        if remote:
            report["range_requests"] = remote.requests
            report["downloaded_bytes"] = sum(x["end"] - x["start"] + 1 for x in remote.requests)
        (out / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "entry_count", "package_bytes", "downloaded_bytes")}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
