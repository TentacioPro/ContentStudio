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


def frame_peak(path, second):
    frame = ffmpeg(
        "-ss", second, "-i", path, "-frames:v", 1, "-vf", "scale=108:192",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads:v", "1", "pipe:1",
    )
    assert len(frame) == 108 * 192 * 3
    return max(frame)


def test_fallback_encodes_captions_and_public_safe_audio(fallback_clip):
    output, result = fallback_clip

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert (report["width"], report["height"]) == (1080, 1920)
    assert report["duration_seconds"] == 36
    assert -16.5 <= report["integrated_lufs"] <= -15.5
    assert report["cue_seconds"] == 11.5
    assert frame_peak(output, 0) < 100
    for second in (1, 18.5, 34):
        assert frame_peak(output, second) > 160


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
