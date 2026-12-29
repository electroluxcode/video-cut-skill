import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from scripts.cut import subtitles
from scripts.media import FFMPEG, FPS, intervals, probe, run, timeline
from scripts.runtime_paths import ROOT


class TimingTests(unittest.TestCase):
    def test_silent_or_no_audio(self):
        self.assertEqual(list(intervals(4, [(0, 4)], [], None)), [(0, 4)])
        self.assertEqual(list(intervals(4, [], [], None)), [(0, 4)])

    @patch("scripts.media.detect", return_value=([], [2, 4, 6, 8]))
    def test_cap_resamples_and_retimes(self, detect):
        shots = timeline([{"duration": 10}], False, 1, 3)
        self.assertEqual([s["in"] for s in shots], [0.5, 4.5, 8.5])
        self.assertEqual([s["start"] for s in shots], [0, 1, 2])
        self.assertEqual(len(timeline([{"duration": 10}], False, None, 1)), 1)

    def test_shot_centers(self):
        self.assertEqual(list(intervals(7, [], [3], 2)), [(0.5, 2.5), (4, 6)])

    def test_retime_and_remove_subtitles(self):
        parts = [{"in": 0, "out": 1, "start": 0, "end": 1},
                 {"in": 3, "out": 5, "start": 1, "end": 3}]
        cues = subtitles("WEBVTT\n\n00:00.250 --> 00:03.500\n甲\n\n00:04.000 --> 00:04.500\n乙", parts)
        self.assertEqual([(s["start"], s["end"]) for s in cues], [(0.25, 1.5), (2, 2.5)])
        with self.assertRaises(ValueError):
            subtitles("00:01.500 --> 00:02.500\nremoved", parts)


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.out = self.work / "成片"

    def cut(self, *args, ok=True):
        proc = subprocess.run([sys.executable, str(ROOT / "run.py"), "cut", *args,
                               "--size", "180", "-o", self.out], cwd=self.work,
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        if ok:
            return json.loads((self.out / "timeline.json").read_bytes())

    def test_speech_gaps_and_overlay(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=c=navy:s=320x180:r=24:d=4",
                      "-f", "lavfi", "-i", "anoisesrc=d=4:r=48000:seed=4321",
                      "-af", "volume=0:enable='between(t,1,3)'", str(self.work / "input.mp4")])
        (self.work / "测试.srt").write_text(
            "1\n00:00:03,100 --> 00:00:03,900\n#video-cut / A|B!", encoding="utf-8")
        report = self.cut("input.mp4", "--titles", "测试.srt", "--gif", "--webp")
        self.assertEqual(len(report["shots"]), 2)
        self.assertEqual(report["cuts"][0]["text"], "#video-cut / A|B!")
        self.assertAlmostEqual(report["duration"], 2.24, delta=0.08)
        self.assertAlmostEqual(report["cuts"][0]["start"], 1.34, delta=0.07)
        self.assertTrue(probe(self.out / "edit.mp4")["audio"])
        self.assertTrue((self.out / "preview.gif").read_bytes().startswith(b"GIF89a"))
        self.assertEqual((self.out / "preview.webp").read_bytes()[8:12], b"WEBP")
        self.assertNotEqual(self.frame(0.4), self.frame(1.8))

    def frame(self, time):
        return subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(time),
            "-i", str(self.out / "edit.mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"])

    def test_scene_detection_and_mixed_audio(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:d=1:r=24",
                      "-f", "lavfi", "-i", "color=white:s=320x180:d=1:r=24",
                      "-filter_complex", "[0][1]concat=n=2:v=1:a=0", str(self.work / "two.mp4")])
        run(FFMPEG + ["-f", "lavfi", "-i", "color=gray:s=180x320:d=1:r=24",
                      "-f", "lavfi", "-i", "anullsrc=r=44100:d=1", str(self.work / "vertical.mp4")])
        report = self.cut("two.mp4", "vertical.mp4", "--shot-seconds", "0.5")
        self.assertEqual([s["frames"] for s in report["shots"]], [FPS // 2] * 3)
        self.assertAlmostEqual(report["duration"], 1.5, places=2)
        self.assertLess(max(self.frame(0.2)), 10)
        self.assertGreater(min(self.frame(0.7)), 245)
        self.assertTrue(probe(self.out / "edit.mp4")["audio"])

    def test_motion_only_and_overwrite_protection(self):
        (self.work / "短片.lrc").write_text("[00:00.00]回声\n[00:00.80]散去", encoding="utf8")
        report = self.cut("短片.lrc", "--aspect", "9:16", "--seed", "0")
        self.assertNotIn("style", report)
        self.assertEqual({c["bg"] for c in report["cuts"]}, {"dotGrid"})
        self.assertLess(sum(self.frame(0.5)) / (180 * 320), 64)
        file = self.out / "edit.mp4"
        result = probe(file)
        self.assertEqual((result["width"], result["height"]), (180, 320))
        self.assertGreater(len(set(self.frame(0.5))), 20)
        original = file.read_bytes()
        self.cut("短片.lrc", ok=False)
        self.assertEqual(file.read_bytes(), original)

    def test_invalid_input_no_partial_output(self):
        (self.work / "bad.srt").write_text("oops")
        self.cut("bad.srt", ok=False)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_selected_technique_preserves_caption_text_and_timing(self):
        (self.work / "caption.srt").write_text(
            "1\n00:00:00,250 --> 00:00:00,900\n我的文字 / #1!", encoding="utf8")
        report = self.cut("caption.srt", "--technique", "enter/riseMask")
        cut = report["cuts"][0]
        self.assertEqual((cut["text"], cut["enter"]), ("我的文字 / #1!", "riseMask"))
        self.assertEqual((cut["start"], cut["end"]), (0.25, 0.9))

    def test_transition_composites_adjacent_video_shots_and_preserves_audio(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:r=24:d=1",
                      "-f", "lavfi", "-i", "color=white:s=320x180:r=24:d=1",
                      "-f", "lavfi", "-i", "anullsrc=r=48000:d=2",
                      "-filter_complex", "[0][1]concat=n=2:v=1:a=0", "-map", "2:a",
                      str(self.work / "two.mp4")])
        report = self.cut("two.mp4", "--technique", "trans/irisOpen")
        self.assertEqual([s["trans"] for s in report["effects"]], [None, "irisOpen"])
        self.assertTrue(probe(self.out / "edit.mp4")["audio"])
        self.assertLess(max(self.frame(0.75)), 10)
        blend = self.frame(1.125)
        self.assertLess(min(blend), 20)
        self.assertGreater(max(blend), 235)
        self.assertGreater(min(self.frame(1.75)), 245)

    def test_invalid_technique_does_not_silently_pick_another(self):
        self.cut("--technique", "enter/barcode", ok=False)
        self.assertFalse(self.out.exists())

    def test_control_validation(self):
        for technique, option, value in [
            ("fx/shake", "--motion-gain", "3"), ("cam/push", "--motion-gain", "-1"),
            ("trans/cover", "--center-x", "50"), ("trans/irisOpen", "--transition-seconds", "nan"),
            ("layout/center", "--text-color", "yellow"), ("fx/invert", "--mix", "101")
        ]:
            with self.subTest(technique=technique, option=option):
                self.cut("--technique", technique, option, value, ok=False)
                self.assertFalse(self.out.exists())

    def test_real_effect_blends_with_original(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:r=24:d=0.6",
                      str(self.work / "black.mp4")])
        report = self.cut("black.mp4", "--technique", "fx/invert", "--mix", "40")
        self.assertEqual(report["options"], {"mix": 40})
        self.assertNotIn("demo", report)
        frame = self.frame(0.125)
        self.assertAlmostEqual(sum(frame)/len(frame), 102, delta=5)
        self.assertLess(max(self.frame(.5)), 10)

    def test_pan_and_zoom_moves_off_center_subject(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:r=24:d=1",
                      "-vf", "drawbox=x=70:y=84:w=20:h=12:color=white:t=fill",
                      str(self.work / "subject.mp4")])
        self.cut("subject.mp4", "--technique", "cam/kenBurns")
        # A 20% zoom around x=76% moves the box from x=80 to about x=47.
        for t, center, width in [(0, 80, 20), (0.5, 64, 22), (0.95, 47, 24)]:
            xs = [i % 320 for i, v in enumerate(self.frame(t)) if v > 128]
            self.assertAlmostEqual(sum(xs) / len(xs), center, delta=2)
            self.assertAlmostEqual(max(xs) - min(xs) + 1, width, delta=1)

    def test_tilt_shift_keeps_focus_band_throughout_video(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:r=24:d=1.5",
                      "-vf", "drawgrid=w=8:h=180:t=4:c=white", str(self.work / "lines.mp4")])
        self.cut("lines.mp4", "--technique", "fx/tiltShift")
        for t in (0, 0.5, 1.4):
            frame = self.frame(t)
            for row in (20, 90, 160):
                pixels = frame[row * 320 + 40:row * 320 + 280]
                contrast = max(pixels) - min(pixels)
                if row == 90:
                    self.assertGreater(contrast, 235)
                else:
                    self.assertLess(contrast, 45)

    def test_dissolve_and_dip_levels(self):
        for label, color in (("dark", "0x404040"), ("light", "0xc0c0c0")):
            run(FFMPEG + ["-f", "lavfi", "-i", f"color={color}:s=320x180:r=24:d=1",
                          str(self.work / (label + ".mp4"))])
        for key, middle in (("crossDissolve", 128), ("dipToBlack", 0), ("dipToWhite", 255)):
            with self.subTest(transition=key):
                self.out = self.work / key
                report = self.cut("dark.mp4", "light.mp4", "--technique", "trans/" + key,
                                  "--transition-seconds", "0.5")
                self.assertEqual(report["effects"][1]["transitionSeconds"], 0.5)
                for time, level in [(0.9, 64), (1.125, (64 + middle)/2), (1.25, middle),
                                    (1.375, (middle + 192)/2), (1.5, 192)]:
                    frame = self.frame(time)
                    self.assertAlmostEqual(sum(frame) / len(frame), level, delta=5)

    def test_parameterized_wipe_changes_actual_frame_and_direction(self):
        for color in ("black", "white"):
            run(FFMPEG + ["-f", "lavfi", "-i", f"color={color}:s=320x180:r=24:d=1",
                          str(self.work / (color + ".mp4"))])
        for direction in ["L", "R"]:
            self.out = self.work / direction
            report = self.cut("black.mp4", "white.mp4", "--technique", "trans/wipe",
                              "--transition-seconds", "0.5", "--param", "dir=" + direction)
            self.assertEqual(report["options"]["param-dir"], direction)
            row = self.frame(1.25)[320*90:320*91]
            if direction == "L":
                self.assertLess(row[40], 10)
                self.assertGreater(row[-40], 245)
            else:
                self.assertGreater(row[40], 245)
                self.assertLess(row[-40], 10)

    def test_fx_event_restarts_for_each_input_shot(self):
        run(FFMPEG + ["-f", "lavfi", "-i", "color=black:s=320x180:r=24:d=1",
                      str(self.work / "black.mp4")])
        self.cut("black.mp4", "black.mp4", "--technique", "fx/invert",
                 "--fx-start", "0.25", "--fx-duration", "0.5")
        for offset in [0,1]:
            self.assertLess(max(self.frame(offset+0.125)), 10)
            self.assertGreater(min(self.frame(offset+0.5)), 245)
            self.assertLess(max(self.frame(offset+0.875)), 10)

    def test_grid_demos(self):
        for group, key in [("cam", "push"), ("fx", "invert"), ("trans", "irisOpen")]:
            with self.subTest(group=group):
                self.out = self.work / group
                report = self.cut("--technique", f"{group}/{key}")
                self.assertEqual(report["sources"], [])
                self.assertEqual(report["demo"], "dotGrid")
                self.assertNotIn("titles", report)
                self.assertFalse(report.get("cuts"))
                spans = [(shot["start"], shot["end"]) for shot in report["shots"]]
                self.assertEqual(spans, [(0, 3), (3, 6)] if group == "trans" else [(0, 3)])
                self.assertEqual(report["effects"][-1][group], key)
                frame = self.frame(1.5)
                if group == "fx":
                    self.assertGreater(sum(v > 180 for v in self.frame(.7)), len(frame) * .60)
                self.assertGreater(sum(v < 55 for v in frame), len(frame) * .60)
                self.assertGreater(sum(v > 180 for v in frame), len(frame) * .03)
                if group == "trans":
                    close_up = self.frame(4.0)
                    self.assertGreater(sum(v < 55 for v in close_up), len(frame) * .60)
                    self.assertGreater(sum(abs(a - b) > 12 for a, b in zip(frame, close_up)), len(frame) * .20)
