"""Media probing, automatic edit decisions and FFmpeg filters."""
import json
import math
from pathlib import Path
import re
import subprocess

FPS = 24
# Seconds in the bundled source.mp4, in presentation order: night, then sunset.
DEMO_SHOTS = ((6, 9), (3, 6))
FFMPEG = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n"]


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise ValueError(proc.stderr[-1500:] or f"{cmd[0]} 运行失败")
    return proc


def probe(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                           "-of", "json", str(path)]).stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"
                  and not s["disposition"].get("attached_pic")), None)
    if video is None:
        raise ValueError(f"{path.name} 缺少视频轨")
    duration = float(video.get("duration") or data["format"].get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"{path.name} 没有有效时长")
    w, h = video["width"], video["height"]
    if any(side.get("rotation", 0) % 180 for side in video.get("side_data_list", [])):
        w, h = h, w
    return {"path": path, "duration": duration, "width": w, "height": h,
            "stream": video["index"], "audio": any(s["codec_type"] == "audio" for s in data["streams"])}


def detect(source, trim, montage):
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(source["path"])]
    if trim and source["audio"]:
        cmd += ["-map", "0:a:0", "-af", "asetpts=PTS-STARTPTS,silencedetect=n=-38dB:d=0.8"]
    elif not montage:
        return [], []
    if montage:
        cmd += ["-map", f"0:{source['stream']}", "-vf", "setpts=PTS-STARTPTS,scale=192:-2,scdet=t=10"]
    log = run(cmd + ["-f", "null", "-"]).stderr
    starts = re.findall(r"silence_start: ([\d.e+-]+)", log)
    ends = re.findall(r"silence_end: ([\d.e+-]+)", log)
    gaps = [(float(a), float(b)) for a, b in zip(starts, ends)]
    scenes = [float(t) for t in re.findall(r"lavfi.scd.time: ([\d.e+-]+)", log)]
    return gaps, scenes


def intervals(duration, gaps, scenes, shot_seconds):
    """Keep speech handles. Never throw away a whole silent clip."""
    spans = []
    cursor = 0
    for a, b in gaps:
        if a > cursor + 0.04:
            spans.append((cursor, min(duration, a + 0.12)))
        cursor = min(duration, max(cursor, b - 0.12)) if b < duration - 0.04 else duration
    if cursor < duration:
        spans.append((cursor, duration))
    if not spans:
        spans = [(0, duration)]
    for start, end in spans:
        bounds = [start, *(t for t in scenes if start + 0.15 < t < end - 0.15), end]
        for a, b in zip(bounds, bounds[1:]):
            if shot_seconds and b - a > shot_seconds:
                a, b = (a + b - shot_seconds) / 2, (a + b + shot_seconds) / 2
            yield a, b


def timeline(sources, trim, shot_seconds, max_shots=None):
    candidates = []
    for i, source in enumerate(sources):
        gaps, scenes = detect(source, trim, shot_seconds or max_shots)
        spans = intervals(source["duration"], gaps, scenes, shot_seconds)
        candidates.extend((i, a, b) for a, b in spans)
    if max_shots and len(candidates) > max_shots:
        last = len(candidates) - 1
        indices = ([last // 2] if max_shots == 1 else
                   [round(i * last / (max_shots - 1)) for i in range(max_shots)])
        candidates = [candidates[i] for i in indices]
    return assemble_shots(candidates)


def demo_timeline(group, shot_seconds=None):
    spans = DEMO_SHOTS if group == "trans" else DEMO_SHOTS[:1]
    candidates = []
    for start, end in spans:
        trim = max(0, (end - start - shot_seconds) / 2) if shot_seconds else 0
        candidates.append((0, start + trim, end - trim))
    return assemble_shots(candidates)


def assemble_shots(candidates):
    shots = []
    frame = 0
    for i, start, end in candidates:
        count = max(1, round((end - start) * FPS))
        shots.append({"source": i, "in": round(start, 6), "out": round(end, 6),
                      "start": frame / FPS, "end": (frame + count) / FPS, "frames": count})
        frame += count
    return shots


def encoder(sources, shots, size, motion, target):
    """Normalize each cut to a precise frame count and matching 48 kHz audio."""
    width, height = size
    cmd = FFMPEG.copy()
    for source in sources:
        cmd.extend(["-i", str(source["path"])])
    if motion:
        cmd.extend(["-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "pipe:0"])
    graph = []
    audio = any(sources[shot["source"]]["audio"] for shot in shots)
    inputs = []
    for n, shot in enumerate(shots):
        i = shot["source"]
        start, end, count = shot["in"], shot["out"], shot["frames"]
        source = sources[i]
        graph.append(
            f"[{i}:{source['stream']}]setpts=PTS-STARTPTS,trim=start={start}:end={end},"
            f"setpts=PTS-STARTPTS,fps={FPS},scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p,"
            f"tpad=stop_mode=clone:stop={count},trim=end_frame={count}[v{n}]")
        inputs.append(f"[v{n}]")
        if audio:
            samples = count * 48000 // FPS
            track = (f"[{i}:a:0]asetpts=PTS-STARTPTS,atrim=start={start}:end={end},"
                     "asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,apad"
                     if source["audio"] else "anullsrc=r=48000:cl=stereo")
            graph.append(f"{track},atrim=end_sample={samples}[a{n}]")
            inputs.append(f"[a{n}]")
    if shots:
        graph.append("".join(inputs) + f"concat=n={len(shots)}:v=1:a={int(audio)}[base]" +
                     ("[audio]" if audio else ""))
        if motion:
            graph.append(f"[base][{len(sources)}:v]overlay=eof_action=pass:repeatlast=0[video]")
        # Use a file for large timelines so Windows can launch the encoder.
        filters = ";".join(graph)
        if len(filters) > 16000:
            script = target.with_suffix(".ffgraph")
            script.write_text(filters, encoding="ascii")
            cmd += ["-/filter_complex", str(script)]
        else:
            cmd += ["-filter_complex", filters]
        cmd += ["-map", "[video]" if motion else "[base]"]
        if audio:
            cmd += ["-map", "[audio]", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(target)]
    return cmd


def gif(source: Path, target: Path):
    filters = ("fps=10,scale='min(600,iw)':-2:flags=lanczos,split[a][b];"
               "[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
    run(FFMPEG + ["-i", str(source), "-vf", filters, "-loop", "0", str(target)])
