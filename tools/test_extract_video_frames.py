"""Synthetic media checks; no game-behavior claims."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import av
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_video_frames import extract


class VideoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.video = self.root / "synthetic.mp4"
        with av.open(str(self.video), mode="w") as container:
            stream = container.add_stream("mpeg4", rate=10)
            stream.width, stream.height, stream.pix_fmt = 16, 16, "yuv420p"
            for i in range(6):
                frame = av.VideoFrame.from_image(Image.new("RGB", (16, 16), (i * 30, 0, 0)))
                for packet in stream.encode(frame):
                    container.mux(packet)
            for packet in stream.encode():
                container.mux(packet)

    def tearDown(self):
        self.temp.cleanup()

    def test_first_presentation_frame_at_or_after_request(self):
        before = self.video.read_bytes()
        report = extract(self.video, self.root / "frames", [.15, .5, 0, .15])
        self.assertEqual([x["requested_seconds"] for x in report["frames"]], [0, .15, .5])
        for item, expected in zip(report["frames"], [0, .2, .5]):
            self.assertAlmostEqual(item["actual_seconds"], expected)
        self.assertEqual(report["sha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual(self.video.read_bytes(), before)
        self.assertIsNone(report["logic_frame_mapping"])

    def test_unreached_time_is_error_not_success(self):
        out = self.root / "incomplete"
        with self.assertRaisesRegex(ValueError, "not reached"):
            extract(self.video, out, [100])
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "incomplete")
        self.assertEqual(manifest["unreached_seconds"], [100])

    def test_existing_directory_never_overwritten(self):
        with self.assertRaisesRegex(ValueError, "already exists"):
            extract(self.video, self.root, [0])

    def test_invalid_times_do_not_create_output(self):
        out = self.root / "invalid"
        for times in ([], [-1], [float("nan")], [float("inf")]):
            with self.assertRaisesRegex(ValueError, "finite nonnegative"):
                extract(self.video, out, times)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
