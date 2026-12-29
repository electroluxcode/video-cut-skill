import json
import unittest

from scripts.media import probe, run
from scripts.runtime_paths import ROOT


class ExampleTests(unittest.TestCase):
    def test_three_landscape_shots(self):
        folder = ROOT / "examples/landscape"
        report = json.loads((folder / "timeline.json").read_bytes())
        self.assertEqual([s["start"] for s in report["shots"]], [0, 2.5, 5])
        self.assertEqual([s["frames"] for s in report["shots"]], [60] * 3)
        self.assertEqual(probe(folder / "source.mp4")["duration"], 9)
        self.assertEqual(len(report["cuts"]), 1)
        self.assertLessEqual(report["cuts"][0]["end"], report["shots"][0]["end"])

    def test_examples_decode_with_matching_durations(self):
        for name, seconds, titles in [("landscape", 7.5, 1), ("signal", 6, 3)]:
            with self.subTest(example=name):
                folder = ROOT / "examples" / name
                report = json.loads((folder / "timeline.json").read_bytes())
                self.assertEqual(report["duration"], seconds)
                self.assertEqual([c["text"] for c in report["cuts"]], ["video-cut"] * titles)
                for file, fps in [("edit.mp4", 24), ("preview.gif", 10)]:
                    path = folder / file
                    stream = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                             "-count_frames", "-show_streams", "-of", "json",
                                             str(path)]).stdout)["streams"][0]
                    self.assertEqual(int(stream["nb_read_frames"]), seconds * fps)
                    self.assertAlmostEqual(float(stream["duration"]), seconds, places=2)
