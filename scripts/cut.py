"""Local video editing with optional timed Canvas graphics."""
import base64
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from . import media
from .runtime_paths import DATA_DIR, ENGINE, WORKSPACE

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


def stream_frames(cmd, page, frames, decoder=None, frame_bytes=0):
    with TemporaryFile() as log, subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log) as proc:
        try:
            with proc.stdin:
                for i in range(frames):
                    if decoder:
                        frame = decoder.stdout.read(frame_bytes)
                        if len(frame) != frame_bytes:
                            raise ValueError(f"原画面在第 {i} 帧提前结束")
                        data = page.evaluate("args => renderFrame(...args)", [i, base64.b64encode(frame).decode()])
                    else:
                        data = page.evaluate("i => renderFrame(i)", i)
                    proc.stdin.write(base64.b64decode(data))
        except BrokenPipeError:
            pass
        if proc.wait():
            log.seek(0)
            raise ValueError(log.read().decode("utf8", errors="replace")[-1500:])


def process_shots(page, base, target, report):
    """Pass one RGBA frame at a time through the selected full-frame technique."""
    decode = media.FFMPEG + ["-i", str(base), "-an", "-pix_fmt", "rgba", "-f", "rawvideo", "pipe:1"]
    encode = media.FFMPEG + ["-f", "image2pipe", "-framerate", str(media.FPS), "-c:v", "png",
                             "-i", "pipe:0", "-i", str(base), "-map", "0:v", "-map", "1:a?",
                             "-c:a", "copy", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                             "-movflags", "+faststart", str(target)]
    with subprocess.Popen(decode, stdout=subprocess.PIPE) as decoder:
        try:
            stream_frames(encode, page, sum(s["frames"] for s in report["shots"]), decoder,
                          report["width"] * report["height"] * 4)
        finally:
            decoder.stdout.close()
        if decoder.wait():
            raise ValueError("无法解码已剪辑的画面")


def render(path, args, report, cmd=None, *, technique=None, footage=None):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as exc:
        raise ValueError("文字动效和指定手法需要安装 Playwright 和 Chromium，请参考 README.md") from exc
    suffix = path.suffix.lower() if path else ""
    text = path.read_text(encoding="utf-8-sig").strip() if path else "video-cut"
    opts = {k: report[k] for k in ("width", "height", "fps", "aspect", "duration")}
    opts.update(options=report.get("options", {}), text=text, suffix=suffix, seed=args.seed, overlay=bool(report["shots"]), technique=technique)
    if suffix in {".srt", ".vtt"}:
        opts["cues"] = subtitles(text, report["shots"] if len(report["sources"]) == 1 else [])
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(offline=True)
            page.add_script_tag(path=str(ENGINE))
            page.add_script_tag(path=str(ENGINE.with_name("video-cut.js")))
            if technique:
                page.add_script_tag(path=str(ENGINE.with_name("extensions.js")))
                page.add_script_tag(path=str(DATA_DIR / "parameters.js"))
                page.add_script_tag(path=str(Path(__file__).with_name("selected.js")))
            if footage or report.get("demo") == "dotGrid":
                opts.update(shots=report["shots"], demo=not footage)
                report["effects"] = page.evaluate("opts => footageRenderer(opts)", opts)
                if footage:
                    process_shots(page, *footage, report)
                else:
                    stream_frames(cmd, page, sum(s["frames"] for s in report["shots"]))
                browser.close()
                return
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
    group = args.technique.split("/")[0] if args.technique else None
    footage = group in {"cam", "fx", "trans"}
    demo = footage and not inputs and not titles
    real_footage = bool(inputs) and footage
    if args.max_shots is not None and (args.max_shots < 1 or not (inputs or demo)):
        raise ValueError("--max-shots 适用于视频输入，请指定正整数")
    if args.shot_seconds is not None and not (0.1 <= args.shot_seconds < math.inf):
        raise ValueError("--shot-seconds 至少为 0.1 秒")
    label = args.inputs[0].stem if args.inputs else args.technique.replace("/", "-")
    out = (args.output_dir or WORKSPACE / label).resolve()
    out.mkdir(parents=True, exist_ok=True)
    outputs = ["edit.mp4", "timeline.json"]
    if args.gif:
        outputs.append("preview.gif")
    if args.webp:
        outputs.append("preview.webp")
    for name in outputs:
        if (out / name).exists():
            raise ValueError(f"已保留 {out / name}，请另选 --output-dir")
    sources = [media.probe(p) for p in inputs]
    if demo:
        shots = media.demo_timeline(group, args.shot_seconds)[:args.max_shots]
    else:
        limit = args.max_shots or (3 if real_footage and group == "trans" else None)
        shots = media.timeline(sources, not args.keep_silence, args.shot_seconds, limit)
    if (real_footage or demo) and group == "trans" and len(shots) < 2:
        raise ValueError("转场至少需要两个镜头，请提供两个片段或含明显切点的视频")
    aspect = args.aspect or ("9:16" if sources and sources[0]["height"] > sources[0]["width"] else "16:9")
    ratio = list(map(int, aspect.split(":")))
    size = [2 * round(args.size * n / min(ratio) / 2) for n in ratio]
    report = {"sources": [p.name for p in inputs], "shots": shots, "aspect": aspect,
              "width": size[0], "height": size[1], "fps": media.FPS,
              "duration": shots[-1]["end"] if shots else None}
    with TemporaryDirectory(dir=out) as work:
        tmp = Path(work)
        movie = tmp / "edit.mp4"
        if args.options:
            report["options"] = args.options
        if args.technique:
            report["technique"] = args.technique
        base = tmp / "base.mp4" if real_footage else movie
        overlay_effect = None if real_footage else args.technique
        if demo:
            report["demo"] = "dotGrid"
        cmd = media.encoder(sources, [] if demo else shots, size, bool(titles or overlay_effect), base)
        if titles:
            report["titles"] = titles.name
        if titles or overlay_effect:
            render(titles, args, report, cmd, technique=overlay_effect)
        else:
            media.run(cmd)
        if real_footage:
            render(None, args, report, technique=args.technique, footage=(base, movie))
        actual = media.probe(movie)
        if abs(actual["duration"] - report["duration"]) > 1 / media.FPS + 0.001:
            raise ValueError("成片时长与计划不一致")
        report["duration"] = actual["duration"]
        if args.gif:
            media.gif(movie, tmp / "preview.gif")
        if args.webp:
            media.webp(movie, tmp / "preview.webp")
        (tmp / "timeline.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf8")
        for name in outputs:
            (tmp / name).rename(out / name)
    print(f"已导出 {actual['duration']:.2f} 秒视频  {out / 'edit.mp4'}")
