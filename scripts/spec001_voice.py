"""Local XTTS-v2 voice and faster-whisper timing spike."""

import argparse
import json
import math
import re
import subprocess
import sys
import threading
import time
import wave
from importlib.metadata import version
from numbers import Real
from pathlib import Path


MAX_CHUNK_WORDS = 20
VRAM_LIMIT_BYTES = 3_800_000_000
JOIN_PAUSE_SECONDS = 0.14


def split_script(script):
    chunks = []
    for line in script.splitlines():
        words = line.split()
        for start in range(0, len(words), MAX_CHUNK_WORDS):
            chunks.append(" ".join(words[start : start + MAX_CHUNK_WORDS]))
    return chunks


def validate_chunks(chunks):
    counts = [len(chunk.split()) for chunk in chunks]
    if not counts or any(not 1 <= count <= MAX_CHUNK_WORDS for count in counts):
        raise ValueError(f"Synthesis needs chunks of 1 to {MAX_CHUNK_WORDS} whitespace words.")
    return counts


def validate_vram(allocator_peak_bytes, device_peak_bytes):
    for label, value in (("PyTorch allocator", allocator_peak_bytes), ("NVIDIA device", device_peak_bytes)):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{label} VRAM reading is unverified.")
        if value >= VRAM_LIMIT_BYTES:
            raise ValueError(f"{label} VRAM was {value:,} bytes and must be below {VRAM_LIMIT_BYTES:,} bytes.")


def validate_word_timings(words, duration):
    checked = []
    previous_end = 0.0
    for index, entry in enumerate(words, 1):
        token = entry.get("word")
        start = entry.get("start")
        end = entry.get("end")
        if not isinstance(token, str) or not token.strip():
            raise ValueError(f"Word timing {index} is missing a nonblank token.")
        if any(
            not isinstance(value, Real) or isinstance(value, bool) or not math.isfinite(value)
            for value in (start, end)
        ):
            raise ValueError(f"Word timing {index} is missing a finite start or end.")
        if not previous_end <= start < end <= duration:
            raise ValueError(f"Word timing {index} is out of order or outside the WAV: {start}–{end} s.")
        checked.append({"word": token.strip(), "start": float(start), "end": float(end)})
        previous_end = end
    if not checked:
        raise ValueError("Word timing output is empty.")
    return checked


def assemble_wav(path, pcm_chunks, sample_rate, pause_seconds=JOIN_PAUSE_SECONDS):
    pause = b"\x00\x00" * round(sample_rate * pause_seconds)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        for index, pcm in enumerate(pcm_chunks):
            if index:
                wav.writeframesraw(pause)
            wav.writeframesraw(pcm)


def wav_duration(path):
    with wave.open(str(path), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    if duration <= 0:
        raise ValueError("The WAV has no audio frames.")
    return duration


def parse_device_memory(output):
    line = re.fullmatch(r"(GPU-[a-zA-Z0-9-]+)\s*,\s*([0-9]+)", output.strip())
    if line is None:
        raise ValueError("NVIDIA must report one physical GPU with a valid memory.used reading in MiB.")
    return line[1], int(line[2]) * 1024**2


def read_device_memory():
    reading = subprocess.run(
        ["nvidia-smi", "--query-gpu=uuid,memory.used", "--format=csv,noheader,nounits"],
        check=True,
        capture_output=True,
        text=True,
        timeout=5,
    )
    return parse_device_memory(reading.stdout)


class DeviceVramSampler:
    def __init__(self, gpu_uuid, interval_seconds):
        self.gpu_uuid = gpu_uuid
        self.interval_seconds = interval_seconds
        self.samples = []
        self.error = None
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.poll, daemon=True)

    def sample(self):
        try:
            gpu_uuid, used_bytes = read_device_memory()
            if gpu_uuid != self.gpu_uuid:
                raise ValueError("NVIDIA reported a different GPU from the idle reading.")
            self.samples.append((time.monotonic(), used_bytes))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.error = str(error)

    def poll(self):
        next_read = time.monotonic() + self.interval_seconds
        while not self.stop.wait(max(0, next_read - time.monotonic())):
            self.sample()
            next_read = max(next_read + self.interval_seconds, time.monotonic())

    def __enter__(self):
        self.sample()
        self.worker.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.worker.join()
        self.sample()

    def metrics(self):
        gaps = [end[0] - start[0] for start, end in zip(self.samples, self.samples[1:])]
        peak = max((reading for _, reading in self.samples), default=None)
        error = self.error
        if not error and len(self.samples) < 3:
            error = "No intermediate NVIDIA reading covered model load or inference."
        return {
            "nvidia_sample_count": len(self.samples),
            "nvidia_sample_interval_seconds": self.interval_seconds,
            "nvidia_max_observed_sample_interval_seconds": max(gaps, default=None),
            "nvidia_observed_peak_used_bytes": peak,
            "nvidia_peak_used_bytes": None if error else peak,
            "nvidia_sampling_error": error,
        }


def write_json(path, document):
    path.write_text(json.dumps(document, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def synthesize(args):
    started = time.monotonic()
    chunks = split_script(args.script.read_text(encoding="utf-8-sig"))
    counts = validate_chunks(chunks)
    if not 1 <= len(args.reference) <= 3:
        raise ValueError("Supply 1 to 3 authorized WAV references.")
    for reference in args.reference:
        if reference.suffix.lower() != ".wav" or not reference.is_file():
            raise ValueError(f"Missing WAV reference: {reference}")
    for filename in ("config.json", "model.pth", "vocab.json"):
        if not (args.model_dir / filename).is_file():
            raise ValueError(f"Missing local XTTS-v2 checkpoint file: {args.model_dir / filename}")

    import numpy as np
    import torch
    from TTS.tts.configs.xtts_config import XttsConfig
    from TTS.tts.models.xtts import Xtts

    metrics = {
        "model": "XTTS-v2",
        "coqui_tts": version("coqui-tts"),
        "transformers": version("transformers"),
        "torch": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "device": "cuda:0",
        "precision": "fp32",
        "cuda_autocast": False,
        "language": "en",
        "cpu_synthesis_fallback": False,
        "seed": 1,
        "speed": args.speed,
        "chunk_word_counts": counts,
        "join_pause_seconds": JOIN_PAUSE_SECONDS,
        "vram_limit_bytes": VRAM_LIMIT_BYTES,
    }
    allocator_peak = None
    sampler = None
    exit_code = 1
    try:
        gpu_uuid, idle_bytes = read_device_memory()
        metrics.update(gpu_uuid=gpu_uuid, nvidia_idle_used_bytes=idle_bytes)
        if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
            raise RuntimeError("XTTS-v2 requires a single visible and available CUDA GPU.")
        metrics["gpu_name"] = torch.cuda.get_device_name(0)

        config = XttsConfig()
        config.load_json(str(args.model_dir / "config.json"))
        sample_rate = config.audio.output_sample_rate
        settings = {
            "temperature": config.temperature,
            "length_penalty": config.length_penalty,
            "repetition_penalty": config.repetition_penalty,
            "top_k": config.top_k,
            "top_p": config.top_p,
            "speed": args.speed,
            "enable_text_splitting": False,
        }
        conditioning = {
            "max_ref_length": config.max_ref_len,
            "gpt_cond_len": config.gpt_cond_len,
            "gpt_cond_chunk_len": config.gpt_cond_chunk_len,
            "sound_norm_refs": config.sound_norm_refs,
        }
        metrics.update(inference=settings, conditioning=conditioning, sample_rate_hz=sample_rate)

        torch.cuda.reset_peak_memory_stats(0)
        sampler = DeviceVramSampler(gpu_uuid, args.sample_interval_ms / 1000)
        cuda_started = time.monotonic()
        clips = []
        with sampler:
            torch.manual_seed(metrics["seed"])
            model = Xtts.init_from_config(config)
            model.load_checkpoint(config, checkpoint_dir=args.model_dir, eval=True, use_deepspeed=False)
            model.to("cuda:0", dtype=torch.float32)
            with torch.inference_mode():
                latent, embedding = model.get_conditioning_latents(
                    audio_path=[str(reference) for reference in args.reference], **conditioning
                )
                for chunk in chunks:
                    generated = model.inference(chunk, "en", latent, embedding, **settings)
                    samples = np.asarray(generated["wav"], dtype=np.float32)
                    if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all() or not samples.any():
                        raise ValueError("XTTS-v2 returned empty, silent, or invalid audio for a synthesis chunk.")
                    clips.append(np.rint(np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
            torch.cuda.synchronize(0)
            allocator_peak = torch.cuda.max_memory_reserved(0)
            metrics["cuda_model_and_inference_seconds"] = time.monotonic() - cuda_started

        assemble_wav(args.output, clips, sample_rate)
        duration = wav_duration(args.output)
        metrics.update(narration_duration_seconds=duration, chunk_duration_seconds=[len(c) / (2 * sample_rate) for c in clips])
        metrics["synthesis_completed"] = True
        metrics["narration_duration_in_target"] = 30 <= duration <= 45
        validate_vram(allocator_peak, sampler.metrics()["nvidia_peak_used_bytes"])
        metrics["vram_pass"] = True
        if not metrics["narration_duration_in_target"]:
            raise ValueError(f"Narration lasted {duration:.3f} s, outside the 30–45 s target.")
        exit_code = 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        metrics["error"] = str(error)
        print(f"synth: {error}", file=sys.stderr)
    finally:
        metrics.setdefault("synthesis_completed", False)
        metrics.setdefault("vram_pass", False)
        metrics["torch_max_reserved_bytes"] = allocator_peak
        if sampler is not None:
            metrics.update(sampler.metrics())
        metrics["elapsed_seconds"] = time.monotonic() - started
        write_json(args.metrics, metrics)
    return exit_code


def captions(args):
    from faster_whisper import WhisperModel

    started = time.monotonic()
    if not args.model_dir.is_dir():
        raise ValueError(f"Missing local faster-whisper model directory: {args.model_dir}")
    duration = wav_duration(args.narration)
    model = WhisperModel(str(args.model_dir), device="cpu", compute_type="int8", local_files_only=True)
    segments, _ = model.transcribe(
        str(args.narration),
        language="en",
        word_timestamps=True,
        beam_size=5,
        vad_filter=False,
        condition_on_previous_text=False,
    )
    words = []
    for segment in segments:
        if not segment.words:
            raise ValueError("Faster-whisper returned a segment without word timing data.")
        words.extend({"word": word.word, "start": word.start, "end": word.end} for word in segment.words)
    words = validate_word_timings(words, duration)
    write_json(args.output, words)
    write_json(
        args.metrics,
        {
            "model": args.model_dir.name,
            "faster_whisper": version("faster-whisper"),
            "ctranslate2": version("ctranslate2"),
            "device": model.model.device,
            "compute_type": model.model.compute_type,
            "language": "en",
            "beam_size": 5,
            "vad_filter": False,
            "condition_on_previous_text": False,
            "word_count": len(words),
            "narration_duration_seconds": duration,
            "elapsed_seconds": time.monotonic() - started,
        },
    )
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    synth = subcommands.add_parser("synth", help="Clone authorized reference WAVs on CUDA and write a PCM narration.")
    synth.set_defaults(run=synthesize)
    synth.add_argument("--script", type=Path, required=True)
    synth.add_argument("--reference", type=Path, action="append", required=True, help="Repeat for up to three WAVs.")
    synth.add_argument("--speed", type=float, default=1.0)
    synth.add_argument("--sample-interval-ms", type=int, default=200)
    transcribe = subcommands.add_parser("captions", help="Transcribe the assembled narration on CPU after XTTS exits.")
    transcribe.set_defaults(run=captions)
    transcribe.add_argument("--narration", type=Path, required=True)
    for subcommand in (synth, transcribe):
        subcommand.add_argument("--model-dir", type=Path, required=True, help="Directory of local model files.")
        subcommand.add_argument("--output", type=Path, required=True)
        subcommand.add_argument("--metrics", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "synth":
        if not math.isfinite(args.speed) or args.speed <= 0:
            parser.error("--speed must be a positive finite number")
        if args.sample_interval_ms <= 0:
            parser.error("--sample-interval-ms must be positive")
    try:
        return args.run(args)
    except (ImportError, OSError, RuntimeError, ValueError, wave.Error) as error:
        print(f"{args.command}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
