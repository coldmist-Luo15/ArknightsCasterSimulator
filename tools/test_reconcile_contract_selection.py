"""Check the frozen 涤墨 observation, its score and its recording evidence."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile_contract_selection import reconcile, verified_response, verify_decoded_frames, verify_frames


ROOT = Path(__file__).resolve().parents[1] / "runs/2026-11-17-phase1b"


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        response, _ = verified_response(ROOT / "dimo-map", "contracts.response.json")
        cls.data = response["data"]
        cls.observation = json.loads((ROOT / "selection-observations.json").read_bytes())
        cls.frames, cls.recording = verify_frames(ROOT, cls.observation)
        cls.video = ROOT / "video-BV12SKp6fEph-720p/video.mp4"

    def test_recording_and_observed_score(self):
        report = reconcile(self.data, self.observation)
        self.assertEqual([report[k] for k in ("selected_count", "node_score", "pack_bonus", "total")],
                         [48, 765, 50, 815])
        self.assertFalse(report["strict_battle_ready"])
        self.assertEqual((self.recording["bvid"], self.recording["cid"]), ("BV12SKp6fEph", 40131823026))
        self.assertTrue(self.recording["decoded_pixels_verified"])
        self.assertEqual(len(self.frames), 10)
        self.assertEqual(len({f["pts"] for f in self.frames}), 6)

    def test_invalid_group_score_and_exclusive_selection_fail(self):
        for key, message in (("score", "subtotal mismatch"), ("nodes", "exclusion conflict")):
            with self.subTest(key=key):
                observation = deepcopy(self.observation)
                group = next(g for g in observation["groups"] if g["pack_id"] == "pack_3")
                if key == "score":
                    group["observed_node_subtotal"] += 1
                else:
                    group["selected_node_ids"].append("node_16")  # Conflicts with observed node_17.
                with self.assertRaisesRegex(ValueError, message):
                    reconcile(self.data, observation)

    def test_changed_cid_fails(self):
        with self.assertRaisesRegex(ValueError, "BV or CID mismatch"):
            verify_frames(ROOT, {**self.observation, "cid": 1})

    def test_manifest_matching_observation_still_needs_matching_playback_request(self):
        data, record = verified_response(ROOT / "bilibili-play-720p", "response.json")
        other = {**record, "resolved_url": record["resolved_url"].replace("cid=40131823026", "cid=1")}
        with patch("reconcile_contract_selection.verified_response", return_value=(data, other)):
            with self.assertRaisesRegex(ValueError, "Playback request BV or CID mismatch"):
                verify_frames(ROOT, self.observation)

    def test_adjacent_decoded_frame_cannot_replace_requested_frame(self):
        other = next(f for f in self.frames if f["requested_seconds"] > self.frames[0]["requested_seconds"])
        with self.assertRaisesRegex(ValueError, "first decoded frame"):
            verify_decoded_frames(self.video, [{**other, "requested_seconds": self.frames[0]["requested_seconds"]}])

    def test_forged_image_fails_even_with_correct_timestamp(self):
        frame = self.frames[0]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "frame.png"
            with Image.open(frame["path"]) as original:
                image = original.copy()
            pixel = image.getpixel((0, 0))
            image.putpixel((0, 0), (pixel[0] ^ 1, *pixel[1:]))
            image.save(path)
            with self.assertRaisesRegex(ValueError, "pixels differ"):
                verify_decoded_frames(self.video, [{**frame, "path": str(path)}])


if __name__ == "__main__":
    unittest.main()
