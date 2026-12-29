"""Local video editing with optional timed Canvas graphics."""
import base64
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from . import media
from .runtime_paths import ENGINE, WORKSPACE

TEXT = {".srt", ".vtt", ".txt", ".lrc", ".json"}
STAMP = r"((?:\d+:)?\d{1,2}:\d{2}[.,]\d+)"


def seconds(value):
    return sum(float(n) * 60**i for i, n in enumerate(reversed(value.replace(",", ".").split(":"))))


def mapped(shot, time):
    progress = (time - shot["in"]) / (shot["out"] - shot["in"])
    return shot["start"] + progress * (shot["end"] - shot["start"])


def subtitles(text, shots):
    cues = []
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        match = re.search(r"(?m)^\s*" + STAMP + r"\s*-->\s*" + STAMP + r"[^\n]*\n", block)
        if not match:
            continue
        start, end = map(seconds, match.groups())
        label = " ".join(re.sub(r"<[^>]*>", "", block[match.end():]).split())
        if not label or end <= start:
            continue
        if shots:
            spans = [(s, max(start, s["in"]), min(end, s["out"])) for s in shots
                     if s["in"] < end and s["out"] > start]
            if not spans:
                continue
            start = mapped(spans[0][0], spans[0][1])
            end = mapped(spans[-1][0], spans[-1][2])
        if cues and start < cues[-1]["end"] - 1e-6:
            raise ValueError("字幕重叠或顺序错误，请先合并同一时段的文字")
        cues.append({"start": start, "end": end, "text": label})
    if not cues:
        raise ValueError("保留片段中没有有效字幕")
    return cues


def stream_frames(cmd, page, frames):
    with TemporaryFile() as log, subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log) as proc:
        try:
            with proc.stdin:
                for i in range(frames):
                    proc.stdin.write(base64.b64decode(page.evaluate("i => renderFrame(i)", i)))
        except BrokenPipeError:
            pass
        if proc.wait():
            log.seek(0)
            raise ValueError(log.read().decode("utf8", errors="replace")[-1500:])


def render(path, args, report, cmd):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as exc:
        raise ValueError("文字动效需要安装 Playwright 和 Chromium，请参考 README.md") from exc
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8-sig").strip()
    opts = {k: report[k] for k in ("width", "height", "fps", "aspect", "duration")}
    opts.update(text=text, suffix=suffix, style=args.style, seed=args.seed, overlay=bool(report["shots"]))
    if suffix in {".srt", ".vtt"}:
        opts["cues"] = subtitles(text, report["shots"] if len(report["sources"]) == 1 else [])
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(offline=True)
            page.add_script_tag(path=str(ENGINE))
            page.add_script_tag(path=str(ENGINE.with_name("video-cut.js")))
            result = page.evaluate(Path(__file__).with_name("motion.js").read_text("utf-8"), opts)
            report.update(result)
            frames = max(1, math.ceil(report["duration"] * media.FPS - 1e-7))
            stream_frames(cmd, page, frames)
            browser.close()
    except Error as exc:
        raise ValueError(str(exc)) from exc


def edit(args):
    inputs = [p.resolve(strict=True) for p in args.inputs]
    titles = args.titles
    if len(inputs) == 1 and inputs[0].suffix.lower() in TEXT:
        if titles:
            raise ValueError("单独制作文字视频时不可重复指定 --titles")
        titles, inputs = inputs[0], []
    if titles and titles.suffix.lower() not in TEXT:
        raise ValueError("标题文件应为 SRT、VTT、LRC、TXT 或工程 JSON")
    if args.max_shots is not None and (args.max_shots < 1 or not inputs):
        raise ValueError("--max-shots 适用于视频输入，请指定正整数")
    if args.shot_seconds is not None and not (0.1 <= args.shot_seconds < math.inf):
        raise ValueError("--shot-seconds 至少为 0.1 秒")
    out = (args.output_dir or WORKSPACE / args.inputs[0].stem).resolve()
    out.mkdir(parents=True, exist_ok=True)
    outputs = ["edit.mp4", "timeline.json"] + (["preview.gif"] if args.gif else [])
    for name in outputs:
        if (out / name).exists():
            raise ValueError(f"已保留 {out / name}，请另选 --output-dir")
    sources = [media.probe(p) for p in inputs]
    shots = media.timeline(sources, not args.keep_silence, args.shot_seconds, args.max_shots)
    aspect = args.aspect or ("9:16" if sources and sources[0]["height"] > sources[0]["width"] else "16:9")
    ratio = list(map(int, aspect.split(":")))
    size = [2 * round(args.size * n / min(ratio) / 2) for n in ratio]
    report = {"sources": [p.name for p in inputs], "shots": shots, "aspect": aspect,
              "width": size[0], "height": size[1], "fps": media.FPS,
              "duration": shots[-1]["end"] if shots else None}
    with TemporaryDirectory(dir=out) as work:
        tmp = Path(work)
        movie = tmp / "edit.mp4"
        cmd = media.encoder(sources, shots, size, bool(titles), movie)
        if titles:
            report["titles"] = titles.name
            render(titles, args, report, cmd)
        else:
            media.run(cmd)
        actual = media.probe(movie)
        if abs(actual["duration"] - report["duration"]) > 1 / media.FPS + 0.001:
            raise ValueError("成片时长与计划不一致")
        report["duration"] = actual["duration"]
        if args.gif:
            media.gif(movie, tmp / "preview.gif")
        (tmp / "timeline.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf8")
        for name in outputs:
            (tmp / name).rename(out / name)
    print(f"已导出 {actual['duration']:.2f} 秒视频  {out / 'edit.mp4'}")
