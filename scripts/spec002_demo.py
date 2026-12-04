"""Render the explicitly approved SPEC-002 demo as a captions-only MP4."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.storyboard import canonical_sha256, compile_storyboard
from contentstudio.tasks import TaskError, TaskService
from scripts.spec001_render import (
    FPS,
    caption_events,
    make_synthetic_bed,
    normalize_audio,
    qa,
    render_ffmpeg,
)


def _require_approved_demo(approved):
    fixture = load_demo_fixture()
    selection = fixture["walkthrough"]["selection"]
    draft = fixture["starters"][selection["candidate_id"]]
    draft["body"][-1]["text"] = fixture["walkthrough"]["edited_close_text"]
    storyboard = compile_storyboard(fixture["ideation"], selection, draft)
    sources = sorted(fixture["ideation"]["sources"], key=lambda source: source["id"])
    receipt = approved["receipt"]
    if (
        approved["storyboard"] != storyboard
        or approved["source_snapshot"] != sources
        or receipt["storyboard_hash"] != canonical_sha256(storyboard)
        or receipt["source_snapshot_hash"] != canonical_sha256(sources)
    ):
        raise ValueError("Approve the exact SPEC-002 demo storyboard and sources first")


def _write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def render_demo(service: TaskService, task_id: str, output: Path) -> dict:
    """Render and check the local demo using the service's current approval."""
    output = output.resolve()
    if output.suffix.lower() != ".mp4":
        raise ValueError("The output path needs an .mp4 filename")
    approved = service.get_approved_storyboard(task_id)
    _require_approved_demo(approved)
    storyboard = approved["storyboard"]
    receipt = approved["receipt"]
    seconds = storyboard["duration_seconds"]
    frames = seconds * FPS

    words, events = [], []
    start = 0
    for beat in storyboard["beats"]:
        tokens = beat["text"].split()
        duration = beat["duration_hint"]
        beat_words = [
            {
                "word": token,
                "start": start + duration * index / len(tokens),
                "end": start + duration * (index + 1) / len(tokens),
            }
            for index, token in enumerate(tokens)
        ]
        words.extend(beat_words)
        events.extend(caption_events(beat_words, frames))
        start += duration

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".spec002-", dir=output.parent) as tmp:
        directory = Path(tmp)
        captions = directory / "demo.words.json"
        _write_json(captions, words)
        bed = make_synthetic_bed(directory, seconds)
        audio = normalize_audio(bed, directory / "normalized.wav")
        rendered = directory / "demo.mp4"
        render_ffmpeg(audio, events, frames, directory, rendered)
        report = qa(rendered, captions)
        if any(abs(report[key] - seconds) > 1 / FPS
               for key in ("duration_seconds", "video_seconds", "audio_seconds")):
            raise ValueError(f"Encoded media does not match the approved {seconds}s duration")

        with rendered.open("rb") as stream:
            media_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
        asset = {
            "storyboard_hash": receipt["storyboard_hash"],
            "source_snapshot_hash": receipt["source_snapshot_hash"],
            "media_sha256": media_sha256,
            "render_mode": "captions_only",
        }
        metadata = directory / "demo.asset.json"
        _write_json(metadata, asset)
        if service.get_approved_storyboard(task_id)["receipt"] != receipt:
            raise ValueError("The storyboard approval changed during rendering")
        rendered.replace(output)
        captions.replace(output.with_suffix(".words.json"))
        metadata.replace(output.with_suffix(".asset.json"))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = render_demo(TaskService(args.db), args.task_id, args.output)
    except (TaskError, ValueError, OSError) as error:
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
        print(f"SPEC-002: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
