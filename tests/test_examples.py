import json
import subprocess
import unittest

from scripts.media import probe, run
from scripts.runtime_paths import ROOT


def animation(path):
    # The WebP container has a duration for each animation frame.
    data = path.read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    pos, duration, frames = 12, 0, 0
    while pos + 8 <= len(data):
        size = int.from_bytes(data[pos+4:pos+8], "little")
        if data[pos:pos+4] == b"VP8X":
            width = 1 + int.from_bytes(data[pos+12:pos+15], "little")
            height = 1 + int.from_bytes(data[pos+15:pos+18], "little")
        if data[pos:pos+4] == b"ANMF":
            duration += int.from_bytes(data[pos+20:pos+23], "little")
            frames += 1
        pos += 8 + size + size % 2
    return width, height, frames, duration / 1000


class ExampleTests(unittest.TestCase):
    def test_extension_previews(self):
        for name, seconds in [("cam-kenBurns", 2.4), ("fx-tiltShift", 1.55),
                              ("trans-crossDissolve", 2.5), ("trans-dipToBlack", 2.5),
                              ("trans-dipToWhite", 2.5)]:
            with self.subTest(name=name):
                path = ROOT / "examples/extensions" / (name + ".webp")
                width, height, count, duration = animation(path)
                self.assertEqual((width, height), (320, 180))
                self.assertGreater(count, 2)
                self.assertAlmostEqual(duration, seconds, delta=0.11)

    def test_three_landscape_shots(self):
        folder = ROOT / "examples/landscape"
        report = json.loads((folder / "timeline.json").read_bytes())
        self.assertEqual([s["start"] for s in report["shots"]], [0, 2.5, 5])
        self.assertEqual([s["frames"] for s in report["shots"]], [60] * 3)
        self.assertEqual(probe(folder / "source.mp4")["duration"], 9)
        self.assertNotIn("titles", report)
        self.assertFalse(report.get("cuts"))

    def test_dark_grid_through_every_title_and_transition(self):
        folder = ROOT / "examples/signal"
        report = json.loads((folder / "timeline.json").read_bytes())
        self.assertEqual([cut["bg"] for cut in report["cuts"]], ["dotGrid"] * 3)
        for name in ("edit.mp4", "preview.webp"):
            pixels = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(folder / name),
                "-vf", "scale=96:54:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-",
            ])
            area = 96 * 54
            for start in range(0, len(pixels), area):
                frame = pixels[start:start + area]
                # Leave space for the type, barcode and transition edge.
                self.assertGreater(sum(y < 48 for y in frame) / area, 0.85,
                                   f"{name} frame {start // area} has a bright background")

    def test_title_height_and_stroke_coverage(self):
        # Sample at 1, 3 and 5 seconds. Crop out the barcode and small captions.
        for file in ("edit.mp4", "preview.webp"):
            heights, ink = [], []
            path = ROOT / "examples/signal" / file
            pixels = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(path), "-vf",
                "fps=1/2,scale=480:270:flags=area,crop=480:40:0:116",
                "-frames:v", "3", "-pix_fmt", "gray", "-f", "rawvideo", "-",
            ])
            for start in range(0, len(pixels), 480 * 40):
                mask = [v > 130 for v in pixels[start:start + 480 * 40]]
                heights.append(sum(sum(mask[i:i + 480]) > 2 for i in range(0, len(mask), 480)))
                ink.append(sum(mask))
            self.assertEqual(len(heights), 3)
            self.assertGreater(min(heights), 24)
            self.assertLessEqual(max(heights) - min(heights), 2, (file, heights))
            self.assertLess(max(ink), min(ink) * 1.2, (file, ink))

    def test_examples_decode_with_matching_durations(self):
        for name, seconds, titles in [("landscape", 7.5, 0), ("signal", 6, 3)]:
            with self.subTest(example=name):
                folder = ROOT / "examples" / name
                report = json.loads((folder / "timeline.json").read_bytes())
                self.assertNotIn("style", report)
                self.assertEqual(report["duration"], seconds)
                self.assertEqual([c["text"] for c in report.get("cuts", [])], ["video-cut"] * titles)
                stream = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                         "-count_frames", "-show_streams", "-of", "json",
                                         str(folder / "edit.mp4")]).stdout)["streams"][0]
                self.assertEqual(int(stream["nb_read_frames"]), seconds * 24)
                self.assertAlmostEqual(float(stream["duration"]), seconds, places=2)
                width, _, frames, duration = animation(folder / "preview.webp")
                self.assertEqual((width, frames, duration), (600, seconds * 10, seconds))
