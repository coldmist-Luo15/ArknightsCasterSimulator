"""引擎与策略在 Windows 工作区、源码包和便携程序中使用相同版本。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.axis_revision import solver_sources
from tools.rolling_checkpoints import source_digest, source_hashes


class SourceVersionTests(unittest.TestCase):
    def test_canonical_text_and_exact_binary(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for suffix in (".py", ".json", ".zip"):
                path = root / ("input" + suffix)
                path.write_bytes(b"one\r\ntwo\r\n")
                a = source_digest(path)
                path.write_bytes(b"one\ntwo\n")
                self.assertEqual(a == source_digest(path), suffix != ".zip")
                path.write_bytes(b"one\ntwo!\n")
                self.assertNotEqual(a, source_digest(path))

    def test_package_sources_can_be_checked_out_under_either_eol(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root / "arkengine").mkdir()
            keys = [*solver_sources(), "arkengine/action_timeline.py"]
            results = []
            for eol in (b"\n", b"\r\n"):
                for k in keys:
                    path = root / k
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(k.encode() + eol)
                results.append((solver_sources(root), source_hashes(root)))
            self.assertEqual(*results)
            (root / "arkengine/action_timeline.py").write_bytes(b"changed")
            self.assertNotEqual(source_hashes(root), results[0][1])


if __name__ == "__main__":
    unittest.main()
