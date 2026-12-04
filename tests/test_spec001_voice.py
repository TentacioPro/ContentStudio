import json
import sys
import wave
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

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


def write_test_wav(path):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 1000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x11\x00" * 1000)


def install_synthesis_boundaries(monkeypatch, allocator_peak, device_peak):
    cuda = SimpleNamespace(
        is_available=lambda: True,
        device_count=lambda: 1,
        get_device_name=lambda device: "QA GPU",
        reset_peak_memory_stats=lambda device: None,
        synchronize=lambda device: None,
        max_memory_reserved=lambda device: allocator_peak,
    )
    torch = SimpleNamespace(
        __version__="test",
        version=SimpleNamespace(cuda="test"),
        cuda=cuda,
        float32=object(),
        manual_seed=lambda seed: None,
        inference_mode=nullcontext,
    )
    config = SimpleNamespace(
        load_json=lambda path: None,
        audio=SimpleNamespace(output_sample_rate=1000),
        temperature=0.75,
        length_penalty=1.0,
        repetition_penalty=5.0,
        top_k=50,
        top_p=0.85,
        max_ref_len=30,
        gpt_cond_len=30,
        gpt_cond_chunk_len=4,
        sound_norm_refs=False,
    )
    model = SimpleNamespace(
        load_checkpoint=lambda *args, **kwargs: None,
        to=lambda *args, **kwargs: None,
        get_conditioning_latents=lambda **kwargs: (None, None),
        inference=lambda *args, **kwargs: {"wav": [0.25] * 32_000},
    )

    class Sampler(nullcontext):
        def __init__(self, gpu_uuid, interval_seconds):
            super().__init__()
            self.interval_seconds = interval_seconds

        def metrics(self):
            return {
                "nvidia_sample_count": 3,
                "nvidia_sample_interval_seconds": self.interval_seconds,
                "nvidia_max_observed_sample_interval_seconds": self.interval_seconds,
                "nvidia_observed_peak_used_bytes": device_peak,
                "nvidia_peak_used_bytes": device_peak,
                "nvidia_sampling_error": None,
            }

    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "TTS.tts.configs.xtts_config", SimpleNamespace(XttsConfig=lambda: config))
    xtts = SimpleNamespace(init_from_config=lambda config: model)
    monkeypatch.setitem(sys.modules, "TTS.tts.models.xtts", SimpleNamespace(Xtts=xtts))
    monkeypatch.setattr(voice, "version", lambda package: "test")
    monkeypatch.setattr(voice, "read_device_memory", lambda: ("GPU-test", 1_200_000_000))
    monkeypatch.setattr(voice, "DeviceVramSampler", Sampler)
    monkeypatch.setattr(voice, "encode_pcm", lambda samples: b"\x00\x20" * len(samples))


@pytest.mark.parametrize(
    ("allocator_peak", "device_peak", "diagnostic"),
    [
        (2_100_000_000, 3_900_000_000, "NVIDIA device VRAM"),
        (3_900_000_000, 3_700_000_000, "PyTorch allocator VRAM"),
        (2_100_000_000, 3_700_000_000, None),
    ],
    ids=["device-over-cap", "allocator-over-cap", "below-both-caps"],
)
def test_synth_cli_enforces_vram_gate_and_records_measured_diagnostics(
    tmp_path, monkeypatch, capsys, allocator_peak, device_peak, diagnostic
):
    install_synthesis_boundaries(monkeypatch, allocator_peak, device_peak)
    script = tmp_path / "script.txt"
    script.write_text("Check the voice output.", encoding="utf-8")
    reference = tmp_path / "reference.wav"
    write_test_wav(reference)
    for filename in ("config.json", "model.pth", "vocab.json"):
        (tmp_path / filename).touch()
    audio = tmp_path / "narration.wav"
    metrics = tmp_path / "synth.json"
    monkeypatch.setattr(sys, "argv", [
        "spec001_voice.py", "synth", "--script", str(script), "--reference", str(reference),
        "--model-dir", str(tmp_path), "--output", str(audio), "--metrics", str(metrics),
    ])

    result = voice.main()

    assert result == (1 if diagnostic else 0)
    measured = json.loads(metrics.read_text(encoding="utf-8"))
    assert measured["torch_max_reserved_bytes"] == allocator_peak
    assert measured["nvidia_peak_used_bytes"] == device_peak
    assert measured["narration_duration_seconds"] == 32.0
    assert measured["narration_duration_in_target"] and measured["synthesis_completed"]
    assert measured["vram_pass"] is (diagnostic is None)
    assert audio.is_file()
    stderr = capsys.readouterr().err
    if diagnostic:
        assert diagnostic in stderr
        assert diagnostic in measured["error"]
    else:
        assert stderr == ""
        assert "error" not in measured


@pytest.mark.parametrize("end", [0.25, 0.625], ids=["zero-width", "valid"])
def test_captions_cli_only_publishes_valid_word_intervals(tmp_path, monkeypatch, capsys, end):
    word = SimpleNamespace(word=" Hello", start=0.25, end=end)
    model = SimpleNamespace(
        model=SimpleNamespace(device="cpu", compute_type="int8_float32"),
        transcribe=lambda *args, **kwargs: (iter([SimpleNamespace(words=[word])]), None),
    )
    whisper = SimpleNamespace(WhisperModel=lambda *args, **kwargs: model)
    monkeypatch.setitem(sys.modules, "faster_whisper", whisper)
    monkeypatch.setattr(voice, "version", lambda package: "test")
    audio = tmp_path / "narration.wav"
    write_test_wav(audio)
    output = tmp_path / "words.json"
    metrics = tmp_path / "captions.json"
    monkeypatch.setattr(sys, "argv", [
        "spec001_voice.py", "captions", "--narration", str(audio), "--model-dir", str(tmp_path),
        "--output", str(output), "--metrics", str(metrics),
    ])

    result = voice.main()

    if end == 0.25:
        assert result == 1
        assert "Word timing 1" in capsys.readouterr().err
        assert not output.exists()
        assert not metrics.exists()
    else:
        assert result == 0
        assert json.loads(output.read_text(encoding="utf-8")) == [{"word": "Hello", "start": 0.25, "end": 0.625}]
        assert json.loads(metrics.read_text(encoding="utf-8"))["word_count"] == 1
