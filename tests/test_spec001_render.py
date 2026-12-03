from pathlib import Path
import json
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "spec001_render.py"
pytestmark = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
    reason="media QA uses local FFmpeg and FFprobe",
)


def invoke(*args):
    return subprocess.run(
        [sys.executable, "-B", str(CLI), *map(str, args)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def ffmpeg(*args):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)],
        capture_output=True,
        check=True,
    ).stdout


def make_video(path, size="1080x1920", duration=30, amplitude=0.235):
    ffmpeg(
        "-f", "lavfi", "-i", f"color=size={size}:rate=1",
        "-f", "lavfi", "-i", f"aevalsrc={amplitude}*sin(2*PI*440*t):s=48000",
        "-t", duration, "-c:v", "libx264", "-threads:v", "2",
        "-preset", "ultrafast", "-c:a", "aac", path,
    )
    return path


@pytest.fixture(scope="module")
def valid_clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("render-media") / "valid.mp4")


def save_captions(tmp_path, words):
    path = tmp_path / "words.json"
    path.write_text(json.dumps(words), encoding="utf-8")
    return path


def test_qa_accepts_encoded_vertical_clip_at_duration_floor(valid_clip, tmp_path):
    captions = save_captions(tmp_path, [{"word": "First", "start": 0, "end": 0.35}])

    result = invoke("qa", "--input", valid_clip, "--captions", captions)

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert (report["width"], report["height"]) == (1080, 1920)
    assert report["duration_seconds"] == 30
    assert -16.5 <= report["integrated_lufs"] <= -15.5
    assert report["caption_words"] == 1


@pytest.mark.parametrize(
    ("options", "error"),
    [
        ({"size": "1920x1080"}, "1080x1920"),
        ({"duration": 29}, "30–45 seconds"),
        ({"duration": 46}, "30–45 seconds"),
        ({"amplitude": 0}, "silent"),
        ({"amplitude": 0.036}, "LUFS"),
    ],
)
def test_qa_rejects_encoded_media_outside_acceptance_limits(tmp_path, options, error):
    video = make_video(tmp_path / "rejected.mp4", **options)
    captions = save_captions(tmp_path, [{"word": "First", "start": 0, "end": 0.35}])

    result = invoke("qa", "--input", video, "--captions", captions)

    assert result.returncode == 1
    assert error in result.stderr


@pytest.mark.parametrize(
    ("words", "error"),
    [
        ([], "nonempty"),
        ([{"word": "", "start": 0, "end": 0.35}], "blank"),
        ([{"word": "First", "start": 0}], "end"),
        ([{"word": "First", "start": True, "end": 2}], "finite"),
        ([{"word": "First", "start": 0, "end": float("inf")}], "finite"),
        ([{"word": "First", "start": -0.25, "end": 0.35}], "time base"),
        ([{"word": "First", "start": 29, "end": 30.1}], "time base"),
        ([{"word": "First", "start": 1, "end": 1}], "positive"),
        (
            [{"word": "First", "start": 2, "end": 3},
             {"word": "Second", "start": 1, "end": 4}],
            "ordered",
        ),
    ],
)
def test_qa_rejects_invalid_word_timings(valid_clip, tmp_path, words, error):
    captions = save_captions(tmp_path, words)

    result = invoke("qa", "--input", valid_clip, "--captions", captions)

    assert result.returncode == 1
    assert error in result.stderr


def test_qa_rejects_video_with_no_audio(valid_clip, tmp_path):
    video = tmp_path / "silent-video-only.mp4"
    ffmpeg("-i", valid_clip, "-an", "-c:v", "copy", video)
    captions = save_captions(tmp_path, [{"word": "First", "start": 0, "end": 0.35}])

    result = invoke("qa", "--input", video, "--captions", captions)

    assert result.returncode == 1
    assert "audio stream" in result.stderr


def test_qa_rejects_unreadable_mp4(tmp_path):
    video = tmp_path / "broken.mp4"
    video.write_bytes(b"not an encoded stream")
    captions = save_captions(tmp_path, [{"word": "First", "start": 0, "end": 0.35}])

    result = invoke("qa", "--input", video, "--captions", captions)

    assert result.returncode == 1
    assert "ffprobe" in result.stderr


def test_render_rejects_captions_past_the_assembled_audio(tmp_path):
    narration = tmp_path / "narration.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=180:sample_rate=48000", "-t", 30, narration)
    captions = save_captions(tmp_path, [{"word": "Late", "start": 29.5, "end": 30.1}])
    output = tmp_path / "sample.mp4"

    result = invoke(
        "render", "--narration", narration, "--captions", captions,
        "--output", output, "--engine", "ffmpeg",
    )

    assert result.returncode == 1
    assert "time base" in result.stderr
    assert not output.exists()


@pytest.fixture(scope="module")
def fallback_clip(tmp_path_factory):
    output = tmp_path_factory.mktemp("fallback") / "sample.mp4"
    return output, invoke("fallback", "--output", output)


def frame_pixels(path, *, second=None, frame=None):
    seek = ("-ss", second) if second is not None else ()
    filters = "scale=216:384"
    if frame is not None:
        filters = rf"select=eq(n\,{frame}),{filters}"
    frame = ffmpeg(
        *seek, "-i", path, "-frames:v", 1, "-vf", filters,
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads:v", "1", "pipe:1",
    )
    assert len(frame) == 216 * 384 * 3
    return list(zip(frame[::3], frame[1::3], frame[2::3]))


def gold_columns(pixels):
    return [
        i % 216
        for i, (r, g, b) in enumerate(pixels)
        if r >= 185 and g >= 170 and g - b >= 45
    ]


def test_fallback_encodes_captions_and_public_safe_audio(fallback_clip):
    output, result = fallback_clip

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert (report["width"], report["height"]) == (1080, 1920)
    assert report["duration_seconds"] == 36
    assert -16.5 <= report["integrated_lufs"] <= -15.5
    assert report["cue_seconds"] == 11.5
    assert not gold_columns(frame_pixels(output, second=0))
    for second in (1, 18.5, 34):
        assert len(gold_columns(frame_pixels(output, second=second))) > 10


def test_active_highlight_moves_between_adjacent_words(fallback_clip):
    output, result = fallback_clip
    assert result.returncode == 0, result.stderr

    gold_centers = []
    for second in (0.75, 1.5):
        pixels = frame_pixels(output, second=second)
        active = gold_columns(pixels)
        assert len(active) > 10
        assert sum(min(rgb) >= 208 and max(rgb) - min(rgb) <= 18 for rgb in pixels) > 20
        gold_centers.append(sum(active) / len(active))

    assert gold_centers[1] - gold_centers[0] > 9


def test_fallback_publishes_word_timings_used_by_qa(fallback_clip):
    output, result = fallback_clip
    assert result.returncode == 0, result.stderr
    sidecar = output.with_suffix(".words.json")

    checked = invoke("qa", "--input", output, "--captions", sidecar)

    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout)["caption_words"] == 33
    words = json.loads(sidecar.read_text(encoding="utf-8"))
    assert words[0] == {"word": "A", "start": 0.5, "end": 1.12}
    assert words[-1] == {"word": "again.", "start": 33.9, "end": 34.52}


@pytest.fixture(scope="module")
def short_word_clip(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("timing")
    narration = tmp_path / "narration.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=180:sample_rate=48000", "-t", 30, narration)
    output = tmp_path / "short-word.mp4"
    words = [
        {"word": "Quick", "start": 5.020, "end": 5.040},
        {"word": "I", "start": 6.002, "end": 6.010},
        {"word": "Supplementary", "start": 6.010, "end": 6.040},
        {"word": "I", "start": 7.000, "end": 7.010},
        {"word": "Supplementary", "start": 7.010, "end": 7.040},
        {"word": "I", "start": 8.015625, "end": 8.0234375},
        {"word": "Supplementary", "start": 8.0234375, "end": 8.03125},
    ]
    captions = save_captions(tmp_path, words)

    result = invoke(
        "render", "--narration", narration, "--captions", captions,
        "--output", output, "--engine", "ffmpeg",
    )

    assert result.returncode == 0, result.stderr
    return output, captions, words


def test_render_displays_a_word_between_frame_start_times(short_word_clip):
    output, captions, words = short_word_clip

    assert not gold_columns(frame_pixels(output, frame=119))
    assert len(gold_columns(frame_pixels(output, frame=120))) > 10
    assert not gold_columns(frame_pixels(output, frame=121))
    assert json.loads(captions.read_text(encoding="utf-8")) == words


def test_render_resolves_colliding_subframe_words(short_word_clip):
    output, _, _ = short_word_clip

    shared = gold_columns(frame_pixels(output, frame=144))
    assert max(shared, default=0) - min(shared, default=0) > 65
    reserved = gold_columns(frame_pixels(output, frame=168))
    assert reserved and max(reserved) - min(reserved) < 10


def test_render_highlights_the_earliest_word_when_subframe_durations_tie(short_word_clip):
    output, _, _ = short_word_clip

    gold = gold_columns(frame_pixels(output, frame=192))

    # Only the narrow first glyph to the left of center should be highlighted.
    assert gold and max(gold) < 108 and max(gold) - min(gold) < 10


def test_fallback_mix_has_audible_cue_at_reported_time(fallback_clip):
    output, result = fallback_clip
    assert result.returncode == 0, result.stderr

    def tone_amplitude(second):
        # A 100ms window at 8kHz contains exactly 88 cycles of the cue.
        pcm = ffmpeg(
            "-ss", second, "-i", output, "-t", 0.1, "-vn",
            "-ar", 8000, "-ac", 1, "-f", "s16le", "pipe:1",
        )
        import math
        import struct

        samples = struct.unpack(f"<{len(pcm) // 2}h", pcm)
        angles = [2 * math.pi * 880 * index / 8000 for index in range(len(samples))]
        return (
            sum(sample * math.sin(theta) for sample, theta in zip(samples, angles)) ** 2
            + sum(sample * math.cos(theta) for sample, theta in zip(samples, angles)) ** 2
        ) ** 0.5 / len(samples)

    assert tone_amplitude(11.57) > 150
    assert tone_amplitude(11.22) < 30
