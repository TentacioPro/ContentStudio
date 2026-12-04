"""Render and verify local 1080x1920 samples for ContentStudio SPEC-001."""

import argparse
from itertools import groupby
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic


WIDTH, HEIGHT, FPS = 1080, 1920, 24
TARGET_LUFS, TOLERANCE = -16.0, 0.5
CUE_SECONDS = 11.5
FALLBACK_SECONDS = 36
TEMPLATE = Path(__file__).resolve().parents[1] / "remotion" / "spec001"
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"


def run(command, **kwargs):
    command = list(map(str, command))
    result = subprocess.run(
        command, capture_output=True, text=True, encoding="utf-8", errors="replace", **kwargs
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise ValueError(f"{Path(command[0]).name} exited {result.returncode}: {detail}")
    return result


def ffmpeg(*args, log_level="error", **kwargs):
    return run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", log_level, "-y", *args],
        **kwargs,
    )


def probe(path):
    return json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                           "-of", "json", path]).stdout)


def duration_in_range(seconds):
    if not 30 <= seconds <= 45:
        raise ValueError(f"Duration must be 30–45 seconds, measured {seconds:g}")


def load_words(path, seconds):
    words = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(words, list) or not words:
        raise ValueError("Captions must be a nonempty JSON array")

    previous_end = 0
    for index, word in enumerate(words, start=1):
        if not isinstance(word, dict):
            raise ValueError(f"Caption {index} must be an object")
        token = word.get("word")
        if not isinstance(token, str) or not token.strip():
            raise ValueError(f"Caption {index} has a blank or missing word")
        for key in ("start", "end"):
            value = word.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                raise ValueError(f"Caption {index} needs a finite {key} time")
        start, end = word["start"], word["end"]
        if start < 0 or end > seconds:
            raise ValueError(f"Caption {index} lies outside the {seconds:g}s time base")
        if start >= end:
            raise ValueError(f"Caption {index} must have a positive duration")
        if start < previous_end:
            raise ValueError(f"Caption {index} must have ordered, non-overlapping timestamps")
        word["word"] = " ".join(token.split())
        previous_end = end
    return words


def loudness(path, *, decode_video=False):
    streams = ["-map", "0:v:0"] if decode_video else []
    result = ffmpeg(
        "-xerror", "-threads", "2", "-i", path, *streams,
        "-map", "0:a:0", "-af", f"{LOUDNORM}:print_format=json", "-f", "null", "-",
        log_level="info",
    )
    match = re.search(r'\{\s*"input_i"\s*:[^{}]+\}', result.stderr)
    if match is None:
        raise ValueError("FFmpeg did not report integrated loudness")
    stats = json.loads(match.group())
    integrated = float(stats["input_i"])
    if not math.isfinite(integrated):
        raise ValueError("Audio is silent or below the EBU R128 absolute gate")
    return stats


def qa(path, captions):
    metadata = probe(path)
    streams = metadata["streams"]
    video = next((stream for stream in streams if stream["codec_type"] == "video"), {})
    audio = next((stream for stream in streams if stream["codec_type"] == "audio"), {})
    width, height = video.get("width"), video.get("height")
    if (width, height) != (WIDTH, HEIGHT):
        raise ValueError(f"Expected encoded dimensions {WIDTH}x{HEIGHT}, found {width}x{height}")
    if not audio:
        raise ValueError("The output has no audio stream")
    seconds = float(metadata["format"]["duration"])
    video_seconds = float(video["duration"])
    audio_seconds = float(audio["duration"])
    duration_in_range(seconds)
    duration_in_range(video_seconds)
    words = load_words(captions, min(seconds, video_seconds, audio_seconds))
    stats = loudness(path, decode_video=True)
    integrated = float(stats["input_i"])
    if abs(integrated - TARGET_LUFS) > TOLERANCE:
        raise ValueError(f"Encoded audio measures {integrated:g} LUFS, expected -16 ±0.5 LUFS")
    return {
        "width": width,
        "height": height,
        "duration_seconds": seconds,
        "video_seconds": video_seconds,
        "audio_seconds": audio_seconds,
        "video_codec": video["codec_name"],
        "audio_codec": audio["codec_name"],
        "integrated_lufs": integrated,
        "true_peak_dbtp": float(stats["input_tp"]),
        "caption_words": len(words),
        "first_caption_seconds": words[0]["start"],
        "last_caption_seconds": words[-1]["end"],
        "decoded": True,
    }


def make_synthetic_bed(directory, seconds):
    bed = directory / "synthetic-bed.wav"
    tones = (
        "0.065*sin(2*PI*110*t)*(0.75+0.25*sin(2*PI*0.35*t))"
        "+0.04*sin(2*PI*165*t)+0.025*sin(2*PI*220*t)"
    )
    ffmpeg(
        "-f", "lavfi", "-i", f"aevalsrc={tones}:s=48000",
        "-af", f"afade=t=in:d=0.2,afade=t=out:st={seconds - 0.4}:d=0.4",
        "-t", seconds, "-c:a", "pcm_s24le", bed,
    )
    return bed


def make_fixture(directory):
    bed = make_synthetic_bed(directory, FALLBACK_SECONDS)
    words = []
    for row, line in enumerate((TEMPLATE / "fallback.txt").read_text(encoding="utf-8").splitlines()):
        for column, token in enumerate(line.split()):
            start = row * 6 + 0.5 + column * 0.68
            words.append({"word": token, "start": round(start, 2), "end": round(start + 0.62, 2)})
    captions = directory / "fixture.words.json"
    captions.write_text(json.dumps(words, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return bed, captions


def mix(source, directory, seconds):
    mixed = directory / "mixed.wav"
    cue_ms = round(CUE_SECONDS * 1000)
    ffmpeg(
        "-i", source,
        "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=0.36",
        "-filter_complex",
        f"[0:a:0]aformat=sample_rates=48000:channel_layouts=mono,apad[base];"
        f"[1:a]volume=0.55,afade=t=in:d=0.02,afade=t=out:st=0.14:d=0.22,"
        f"adelay={cue_ms}:all=1[cue];[base][cue]amix=inputs=2:normalize=0[audio]",
        "-map", "[audio]", "-t", f"{seconds:.9f}", "-c:a", "pcm_f32le", mixed,
    )
    return normalize_audio(mixed, directory / "normalized.wav")


def normalize_audio(source, normalized):
    measured = loudness(source)
    filters = (
        f"{LOUDNORM}:measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
        f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:"
        f"offset={measured['target_offset']}:linear=true"
    )
    ffmpeg("-i", source, "-map", "0:a:0", "-af", filters, "-ar", "48000",
           "-c:a", "pcm_s24le", normalized)
    return normalized


def caption_events(words, frames):
    groups = []
    for word in words:
        if (
            not groups
            or len(groups[-1]) == 5
            or word["start"] - groups[-1][-1]["end"] > 0.75
            or sum(len(w["word"]) + 1 for w in groups[-1]) + len(word["word"]) > 36
        ):
            groups.append([])
        groups[-1].append(word)
    active_frames = [None] * frames
    short_words = {}
    for group in groups:
        line = [token["word"] for token in group]
        for index, word in enumerate(group):
            start = math.ceil(word["start"] * FPS)
            end = math.ceil(word["end"] * FPS)
            event = {"first_frame": start, "end_frame": end, "active": index, "line": line}
            if end > start:
                active_frames[start:end] = [event] * (end - start)
                continue

            # This interval contains no frame start. Its whole duration falls in
            # the preceding frame. On a collision, prefer the longest interval
            # and keep the earlier word when durations are equal.
            frame = start - 1
            duration = round(word["end"] - word["start"], 9)
            if frame not in short_words or duration > short_words[frame][0]:
                short_words[frame] = (duration, event)

    for frame, (_, event) in short_words.items():
        existing = active_frames[frame]
        # Preserve a caption whose only frame already starts within its interval.
        if existing is None or existing["end_frame"] - existing["first_frame"] > 1:
            active_frames[frame] = event

    events = []
    start = 0
    for event, run in groupby(active_frames):
        end = start + sum(1 for _ in run)
        if event is not None:
            events.append({**event, "first_frame": start, "end_frame": end})
        start = end
    return events


def ass_time(frame):
    # ASS stores centiseconds. A timestamp midway between frames keeps
    # rounding on the correct side of each frame's presentation time.
    centiseconds = round(max(0, frame - 0.5) * 100 / FPS)
    minutes, remainder = divmod(centiseconds, 6000)
    whole, hundredths = divmod(remainder, 100)
    return f"0:{minutes:02}:{whole:02}.{hundredths:02}"


def render_ffmpeg(audio, events, frames, directory, rendered):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Captions,Arial,68,&H00F7FAFF,&H00F7FAFF,&H0015110D,&H0015110D,-1,0,0,0,100,100,0,0,1,4,0,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    unescapeable = str.maketrans({"\\": "＼", "{": "｛", "}": "｝"})
    for event in events:
        words = [word.translate(unescapeable) for word in event["line"]]
        index = event["active"]
        words[index] = r"{\c&H76DCF9&}" + words[index] + r"{\r}"
        start, end = ass_time(event["first_frame"]), ass_time(event["end_frame"])
        rows.append(f"Dialogue: 0,{start},{end},Captions,,0,0,0,,{' '.join(words)}")
    (directory / "captions.ass").write_text(header + "\n".join(rows) + "\n", encoding="utf-8")
    ffmpeg(
        "-f", "lavfi", "-i", f"color=c=0x11151c:s={WIDTH}x{HEIGHT}:r={FPS}",
        "-i", audio, "-vf", "ass=captions.ass", "-frames:v", frames,
        "-c:v", "libx264", "-preset", "veryfast", "-threads:v", "3",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", rendered, cwd=directory,
    )


def render_remotion(audio, events, frames, directory, rendered, browser):
    props = directory / "props.json"
    props.write_text(json.dumps({"frames": frames, "events": events}), encoding="utf-8")
    video = directory / "remotion-video.mp4"
    # Remotion renders the video track. FFmpeg muxes the identical normalized WAV
    # used by the fallback without re-encoding the rendered frames.
    command = ["node", TEMPLATE / "render.mjs", props, video]
    if browser:
        command.append(browser.resolve())
    environment = {**os.environ, "TEMP": str(directory), "TMP": str(directory),
                   "TMPDIR": str(directory)}
    run(command, cwd=TEMPLATE, env=environment)
    ffmpeg("-i", video, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", rendered)


def render(args):
    started = monotonic()
    output = args.output.resolve()
    if output.suffix.lower() != ".mp4":
        raise ValueError("The output path needs an .mp4 filename")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".spec001-", dir=output.parent) as tmp:
        directory = Path(tmp)
        if args.command == "fallback":
            source, captions = make_fixture(directory)
        else:
            source, captions = args.narration.resolve(), args.captions.resolve()

        source_seconds = float(probe(source)["format"]["duration"])
        duration_in_range(source_seconds)
        words = load_words(captions, source_seconds)
        if args.command == "render":
            loudness(source)
        frames = math.ceil(source_seconds * FPS)
        audio = mix(source, directory, frames / FPS)
        mixed = monotonic()

        rendered = directory / "rendered.mp4"
        events = caption_events(words, frames)
        if args.engine == "remotion":
            render_remotion(audio, events, frames, directory, rendered, args.browser_executable)
        else:
            render_ffmpeg(audio, events, frames, directory, rendered)
        encoded = monotonic()
        report = qa(rendered, captions)
        rendered.replace(output)
        if args.command == "fallback":
            captions.replace(output.with_suffix(".words.json"))

    done = monotonic()
    return {
        **report,
        "engine": args.engine,
        "source_seconds": source_seconds,
        "cue_seconds": CUE_SECONDS,
        "audio_setup_and_mix_seconds": round(mixed - started, 2),
        "render_seconds": round(encoded - mixed, 2),
        "qa_seconds": round(done - encoded, 2),
        "elapsed_seconds": round(done - started, 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("qa", help="verify an encoded clip and its word timings")
    check.add_argument("--input", required=True, type=Path)
    check.add_argument("--captions", required=True, type=Path)

    for name, engine in (("render", "remotion"), ("fallback", "ffmpeg")):
        command = commands.add_parser(name)
        command.add_argument("--engine", choices=("remotion", "ffmpeg"), default=engine)
        command.add_argument("--output", required=True, type=Path)
        command.add_argument("--browser-executable", type=Path)
        if name == "render":
            command.add_argument("--narration", required=True, type=Path)
            command.add_argument("--captions", required=True, type=Path)

    args = parser.parse_args()
    try:
        report = qa(args.input, args.captions) if args.command == "qa" else render(args)
    except (ValueError, OSError, KeyError, OverflowError) as error:
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
        print(f"SPEC-001: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
