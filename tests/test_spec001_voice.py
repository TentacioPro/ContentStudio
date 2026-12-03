import wave
from pathlib import Path

import pytest

from scripts import spec001_voice as voice


def test_fixed_narration_preserves_word_order_and_stays_within_chunk_limit():
    script = (Path(__file__).resolve().parents[1] / "fixtures/spec001/script.txt").read_text(encoding="utf-8")
    chunks = voice.split_script(script)

    assert " ".join(chunks).split() == script.split()
    assert 75 <= len(script.split()) <= 85
    assert all(1 <= len(chunk.split()) <= 20 for chunk in chunks)


def test_long_line_splits_without_dropping_words():
    words = [str(number) for number in range(21)]

    assert voice.split_script(" \t".join(words)) == [" ".join(words[:20]), "20"]


@pytest.mark.parametrize("chunk", [" ", "word " * 21])
def test_rejects_invalid_synthesis_chunks(chunk):
    with pytest.raises(ValueError, match="1 to 20"):
        voice.validate_chunks([chunk])


def test_accepts_both_vram_readings_one_byte_below_the_cap():
    voice.validate_vram(3_799_999_999, 3_799_999_999)


@pytest.mark.parametrize(
    ("allocator", "device"),
    [
        (3_800_000_000, 3_799_999_999),
        (3_799_999_999, 3_800_000_000),
        (None, 3_799_999_999),
        (3_799_999_999, None),
        (0, 3_799_999_999),
        (float("nan"), 3_799_999_999),
    ],
)
def test_rejects_vram_at_the_cap_or_unverified(allocator, device):
    with pytest.raises(ValueError, match="VRAM"):
        voice.validate_vram(allocator, device)


def test_exports_trimmed_words_with_ordered_timings_from_frame_zero():
    words = [{"word": " Hello", "start": 0.0, "end": 0.5}, {"word": " world!", "start": 0.5, "end": 1.0}]

    assert voice.validate_word_timings(words, 1.0) == [
        {"word": "Hello", "start": 0.0, "end": 0.5},
        {"word": "world!", "start": 0.5, "end": 1.0},
    ]


def test_accepts_numeric_scalar_timing_types_from_transcription():
    class AlignedTime(float):
        pass

    checked = voice.validate_word_timings(
        [{"word": "Hello", "start": AlignedTime(0), "end": AlignedTime(0.5)}], 1.0
    )

    assert checked == [{"word": "Hello", "start": 0.0, "end": 0.5}]
    assert type(checked[0]["start"]) is float
    assert type(checked[0]["end"]) is float


@pytest.mark.parametrize(
    "words",
    [
        [],
        [{"word": "here", "start": 0.25}],
        [{"word": "here", "start": None, "end": 0.5}],
        [{"word": "here", "start": 0, "end": float("nan")}],
        [{"word": "here", "start": 0, "end": float("inf")}],
        [{"word": "here", "start": 0, "end": 1.01}],
        [{"word": "here", "start": -0.01, "end": 0.5}],
        [{"word": "here", "start": 0.5, "end": 0.5}],
        [{"word": "here", "start": 0.5, "end": 0.25}],
        [{"word": " ", "start": 0, "end": 0.5}],
        [{"word": "here", "start": False, "end": 0.5}],
        [{"word": "first", "start": 0.2, "end": 0.4}, {"word": "second", "start": 0.1, "end": 0.5}],
        [{"word": "first", "start": 0.2, "end": 0.4}, {"word": "second", "start": 0.3, "end": 0.5}],
    ],
)
def test_rejects_missing_nonfinite_unordered_or_out_of_range_timings(words):
    with pytest.raises(ValueError, match="timing"):
        voice.validate_word_timings(words, 1.0)


def test_assembled_wav_preserves_order_and_join_on_its_time_base(tmp_path):
    audio = tmp_path / "narration.wav"

    voice.assemble_wav(audio, [b"\x11\x00" * 100, b"\x22\x00" * 50], 1000, pause_seconds=0.14)

    with wave.open(str(audio)) as wav:
        assert wav.getframerate() == 1000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getnframes() == 290
        assert wav.readframes(290) == b"\x11\x00" * 100 + b"\x00\x00" * 140 + b"\x22\x00" * 50
    assert voice.wav_duration(audio) == pytest.approx(0.29)


def test_device_memory_uses_binary_mib():
    assert voice.parse_device_memory("GPU-267b77a7, 1307\n") == ("GPU-267b77a7", 1_370_488_832)


@pytest.mark.parametrize("output", ["", "GPU-one, [N/A]", "GPU-one, 8\nGPU-two, 9", "GPU-one, -1"])
def test_device_memory_rejects_missing_or_ambiguous_gpu_reading(output):
    with pytest.raises(ValueError, match="NVIDIA"):
        voice.parse_device_memory(output)
