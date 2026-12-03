---
spec_hash: 229e76c08cf8e63a5149ecc30ced3e4f0d8ce74124f55b690d0c48148521c7e5
---

# SPEC-001 · Local voice, captions, and vertical render spike

## Goal

Use one working day on the RTX 3050 Laptop GPU (4,096 MiB) to decide whether the local English media pipeline is viable for ContentStudio. From a fixed original script, produce one 30–45 second vertical sample using XTTS-v2 voice, faster-whisper word timings, a curated SFX mix, Remotion, and FFmpeg. Report a go/no-go with measured evidence. Either result leaves the key-free hosted demo using pre-rendered samples.

## Non-goals

- Product UI, FastAPI endpoints, hosted inference, or a production render queue.
- Multilingual synthesis, model training, or a benchmark across devices or model sizes.
- Producing the later batch of demo shorts or publishing anyone’s voice.

## Interfaces

| Stage | Input | Observable output |
|---|---|---|
| Voice | Fixed English script expected to take 30–45 seconds, plus 1–3 authorized local WAV references | Narration WAV, synthesis chunk word counts, elapsed time, and peak VRAM measurements. |
| Captions | Final assembled narration on the render time base | JSON array of words with fields **word**, **start**, and **end**. Timestamps are seconds from frame zero. |
| Mix and render | Narration, word timings, one known SFX cue, and one local Remotion composition | MP4 with captions and mixed audio, plus FFprobe stream metadata and integrated loudness measured from the finished audio stream. |
| Handoff | Outcome of each stage, including failures and any fallback exercised | Sanitized Markdown report with fixture identifiers, tool and model versions, exact settings, elapsed times, measurements, outcome, and recommended demo path. |

## Invariants

- Run the stages serially and release the XTTS CUDA process before transcription or rendering. Use CPU transcription if preferred for the spike. Record the actual device and compute type. Use the fixed script for synthesis and the exported word timings for captions and QA.
- Limit each synthesized chunk to 20 whitespace-separated words. Keep chunk order and use the assembled narration as the timing reference so pauses and joins are reflected in the captions. Disclose the XTTS precision and any fallback used.
- Define the stated 3.8 GB cap as 3,800,000,000 bytes. Capture the PyTorch allocator’s maximum reserved bytes from before model load through the last chunk. Sample total device VRAM over the same interval, with an idle baseline, using NVIDIA’s reported MiB converted to bytes. Record the interval and both peaks so the report distinguishes an allocator high-water mark from sampled whole-device usage.
- Put worker worktrees, model caches, render dependencies, and raw outputs on D:. Use the project’s ignored local media paths or a D: scratch directory for WAVs, generated voice, and raw renders. Use only the owner’s approved sample or a fixture with explicit permission for voice synthesis. Commit only cleared fixture text and redacted metrics. [Repository privacy rules](../AGENTS.md)

## Acceptance tests

1. **Local voice.** A fresh process completes the real XTTS-v2 CUDA run using the authorized English reference fixture. Every chunk has 1–20 words. The resulting WAV is playable and contains the complete script in order. Both recorded VRAM peaks are strictly less than 3,800,000,000 bytes, with no CUDA out-of-memory error or CPU synthesis fallback. If a measurement is unavailable or ambiguous, record that voice feasibility is unverified. [PyTorch peak memory API](https://docs.pytorch.org/docs/stable/generated/torch.cuda.memory.max_memory_reserved.html)
2. **Word timing.** Run faster-whisper with word timestamps enabled. The JSON contains nonblank word tokens with finite, ordered start and end values and a positive interval for each word. All timestamps fall within the final narration time base and that time base fits the MP4. Audition the first words, a chunk join, and the closing words against the highlighted captions to check sync across the short. [faster-whisper](https://github.com/SYSTRAN/faster-whisper#word-level-timestamps)
3. **Mix and render.** The finished MP4 decodes, has an audio stream, and has an encoded frame size of 1080 × 1920 and a duration of 30–45 seconds inclusive. A playback check confirms intelligible narration and an audible cue at its intended point. Measure EBU R128 integrated loudness on the encoded audio stream. An audio stream passes if it is non-silent and measures −16.0 LUFS within ±0.5 LU. [Remotion composition](https://www.remotion.dev/docs/composition) · [FFmpeg loudness filters](https://www.ffmpeg.org/ffmpeg-filters.html#loudnorm)
4. **QA rejects bad inputs.** Use pytest first to exercise the validator with a chunk over 20 words, a VRAM reading at the cap, missing or out-of-range word timings, incorrect encoded dimensions or duration, and silent or out-of-tolerance audio. Run the same checks on the real output and record the commands and results. Keep human playback and hardware gates separate from the automated results.
5. **One-day decision.** Record **GO** only if the real run passes items 1–4 within one working day, including setup. If a gate fails, authorized audio is unavailable, or a required measurement stays unverified at cutoff, record **NO-GO** with the measured results and the first blocker. Recommend the captions-only FFmpeg path if it produces a verified sample in the time box. Otherwise use a pre-rendered sample cleared for use. Carry the fallback decision into the demo plan and preserve the approval gate for private voice references.

## Work order

Capture tool and disk preflight and start the one-day clock. Exercise captions, mix, and render with cleared fixtures while the voice environment is being prepared, then run the full chain once the authorized voice input is available. Measure the resulting MP4 and write the decision before the cutoff.
