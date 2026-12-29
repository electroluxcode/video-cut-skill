"""Render both examples offline, replacing only their generated outputs on success."""
import argparse
import base64
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.cut import stream_frames
from scripts.media import FFMPEG, FPS

EXAMPLES = ROOT / "examples"
JOBS = {
    "landscape": ["examples/landscape/source.mp4", "--titles", "examples/landscape/title.json",
                  "--shot-seconds", "2.5", "--max-shots", "3"],
    "signal": ["examples/signal/project.json"],
}


def landscape(folder, target):
    from playwright.sync_api import sync_playwright

    names = ["day-floating-islands", "sunset-ocean", "night-starry-moon"]
    images = ["data:image/png;base64," + base64.b64encode((folder / (n + ".png")).read_bytes()).decode()
              for n in names]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True)
        page.evaluate((EXAMPLES / "landscape/scene.js").read_text("utf8"), images)
        cmd = FFMPEG + ["-framerate", str(FPS), "-f", "image2pipe", "-c:v", "png",
                        "-i", "pipe:0", "-pix_fmt", "yuv420p", "-c:v", "libx264",
                        "-crf", "16", "-movflags", "+faststart", str(target)]
        stream_frames(cmd, page, 9 * FPS)
        browser.close()


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panoramas", type=Path, help="从三幅本地全景 PNG 重建风景输入视频")
    args = parser.parse_args()
    with TemporaryDirectory(dir=EXAMPLES) as tmp:
        source = Path(tmp) / "source.mp4"
        if args.panoramas:
            landscape(args.panoramas, source)
        for name, params in JOBS.items():
            if name == "landscape" and source.exists():
                params = [source, *params[1:]]
            subprocess.run([sys.executable, "run.py", "cut", *params, "--gif", "--size", "540",
                            "--output-dir", Path(tmp) / name], cwd=ROOT, check=True)
        if source.exists():
            source.replace(EXAMPLES / "landscape/source.mp4")
        for name in JOBS:
            for file in ("edit.mp4", "timeline.json", "preview.gif"):
                (Path(tmp) / name / file).replace(EXAMPLES / name / file)
            print(EXAMPLES / name)


if __name__ == "__main__":
    build()
