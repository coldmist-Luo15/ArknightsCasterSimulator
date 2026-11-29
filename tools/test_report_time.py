import unittest

from arkengine.report_time import annotate_stage_times


class ReportTimeTests(unittest.TestCase):
    def test_absolute_time_does_not_replace_cost_or_relative_evidence(self):
        bar = {"dp": 11, "ruler_display": "0/29"}
        report = {
            "events": [{"frame": f} for f in (0, 29, 30, 330, 331, 1800)],
            "cost_samples": [{"frame": 331, "cost_bar": bar}],
            "relative_schedule": [{"frame": 9}],
            "cast": {"events": [{"frame": 330}], "relative_to_commit": {"events": [{"frame": 1}]}},
            "mode_replay": {"scenarios": [{"replay": {"events": [{"frame": 331}]}}]},
            "source": {"video_frame": 331},
        }
        annotate_stage_times(report)
        self.assertEqual([e["logic_timecode"] for e in report["events"]],
                         ["00:00:00", "00:00:29", "00:01:00", "00:11:00", "00:11:01", "01:00:00"])
        self.assertEqual(report["cost_samples"][0], {
            "frame": 331, "cost_bar": bar, "logic_time": "11秒1帧", "logic_timecode": "00:11:01"})
        self.assertEqual(report["relative_schedule"], [{"frame": 9}])
        self.assertEqual(report["cast"]["relative_to_commit"]["events"], [{"frame": 1}])
        self.assertEqual(report["source"], {"video_frame": 331})
        self.assertEqual(report["mode_replay"]["scenarios"][0]["replay"]["events"][0]["logic_time"], "11秒1帧")

    def test_report_without_absolute_anchor(self):
        report = {"status": "relative_only", "events": [{"frame": 10}]}
        annotate_stage_times(report)
        self.assertEqual(report["events"], [{"frame": 10}])
