# SPEC-001 · Local media spike

**NO-GO for local XTTS-v2 within the tested VRAM budget.** The best complete run used 3,904,897,024 bytes of sampled device VRAM against a strict 3,800,000,000-byte cap. Use the verified FFmpeg captions-only fallback for the key-free demo.

The one-day spike started with preflight at 21:04 IST on 3 December 2026. The laptop reported an NVIDIA GeForce RTX 3050 Laptop GPU with 4,096 MiB and driver 591.59. The worker installed the CUDA runtime, checkpoint, transcription models, and Chromium/Remotion dependencies in isolated D: scratch directories. The system Python had a CPU-only PyTorch build.

## Voice

The reference was the OpenVoice demo's explicitly published cloning fixture. The coordinator decoded the first 12 seconds to 24,000 Hz, mono PCM WAV. Reference WAV SHA-256 is **aa832e854fa648b5cc254d1ab7d84790f56c4f33cc413d85b477d159563410ac**. The XTTS-v2 v2.0.3 model file SHA-256 is **c7ea20001c6a0a841c77e252d8409f6a74fb423e79b3206a0771ba5989776187**. The model and cloned audio stayed outside Git for local noncommercial evaluation. [OpenVoice fixture](https://github.com/myshell-ai/OpenVoice/blob/main/demo_part1.ipynb) · [XTTS-v2 license](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt)

| Attempt | Result | Duration | PyTorch allocator peak | Sampled device peak |
|---|---|---:|---:|---:|
| FP32, speed 1.00 | Completed. Duration and device VRAM missed the gates. | 23.152 s | 2,174,746,624 B | 3,930,062,848 B |
| FP16 and autocast, speed 0.70 | CUDA device-side assertion. The partial sample only covers work before the failure. | — | — | 2,478,833,664 B partial |
| FP32, speed 0.70 | Completed. Duration passed and device VRAM exceeded the cap by 104,897,024 B. | 32.763 s | 2,285,895,680 B | 3,904,897,024 B |

The 0.70 run used Coqui TTS 0.28.0, Transformers 5.18.0, PyTorch 2.8.0+cu126, CUDA 12.6, English, seed 1, and five chunks of 16, 18, 17, 18 and 11 words. The 211 device samples were set for 200 ms spacing, with a largest observed gap of 250 ms and an idle baseline of 1,732,247,552 bytes. Model loading and inference ran for 41.953 seconds and the full command took 50.25 seconds. The tested cap was strictly below 3,800,000,000 bytes for both measurements. The runtime used the GPU without a CPU synthesis fallback.

The first setup attempt missed the Python **six** dependency. The next reached CUDA, then hit a cache API mismatch with Transformers 5.25.1. Installing **six** and pinning Transformers to 5.18.0 recovered synthesis. Remotion was kept outside the measured CUDA runs.

## Captions

The selected transcription used faster-whisper 1.2.1 with small.en revision **d1d751a5f8271d482d14ca55d9e2deeebbae577f** and CTranslate2 4.9.1 on CPU, using **int8_float32** compute. With English, beam size 5, VAD off and prior-window text conditioning disabled, the run took 10.734 seconds. All 80 positive, ordered intervals stayed inside the decoded narration. All 80 tokens matched the normalized script, from 0.00–0.32 s for the first word to 31.80–32.24 s for the final word. An independent check confirmed four 140 ms silent chunk joins in the WAV.

The original base.en run exposed NumPy timing-scalar handling and a zero-width interval. The worker repaired scalar validation and disabled prior-window conditioning to obtain positive intervals. The resulting base.en output recognized one token differently. Small.en matched all 80 words without relaxing the timing validator.

## Video and audio

| Sample | Encoded video | Duration | Integrated loudness | True peak |
|---|---|---:|---:|---:|
| FFmpeg captions-only fallback | H.264/AAC, 1080 × 1920 | 36.000 s | −16.01 LUFS | −3.36 dBTP |
| Remotion captions-only fixture | H.264/AAC, 1080 × 1920 | 36.000 s | −16.01 LUFS | −3.36 dBTP |
| FFmpeg subframe fixture | H.264/AAC, 1080 × 1920 | 30.000 s | −15.94 LUFS | −8.12 dBTP |
| Remotion subframe fixture | H.264/AAC, 1080 × 1920 | 30.000 s | −15.94 LUFS | −8.12 dBTP |
| Remotion with XTTS-v2 narration and base.en timings | H.264/AAC, 1080 × 1920 | 32.792 s | −16.08 LUFS | −1.49 dBTP |
| Remotion with XTTS-v2 narration and selected small.en timings | H.264/AAC, 1080 × 1920 | 32.792 s | −16.08 LUFS | −1.49 dBTP |

The 36-second fixture contains 33 timed words and an original 880 Hz cue at 11.50 seconds. FFmpeg decoded both streams. Encoded frames showed active-word highlights at the opening, middle, and closing, and the encoded cue was confirmed by frequency analysis. After review, both engines highlighted an isolated 20 ms word on frame 120 of the regression clip. The updated FFmpeg fallback decoded and matched the original SHA-256 **98cc34d7a871048bb03d502dd0cb718067979b82511cfd3bc4243849d7e561f8**.

The selected narrated clip took 70.12 seconds to mix, render and check. An independent decode and a second invocation of encoded QA passed. Frames 5, 157, and 768 showed the highlighted opening word, the first word across a chunk join, and the closing word. The decoded 880 Hz cue amplitude was 2,465.6 PCM units in its window, compared with 73.7 before and 16.4 after. An independent Small.en transcription of audio decoded from the finished MP4 recovered the same 80 normalized words with a maximum timing shift of 40 ms. All three sampled highlight frames fell within the corresponding decoded-audio intervals. Human listening and caption sync sign-off remain unverified.

Tool versions for the render verification were Python 3.11.9, FFmpeg and FFprobe 9.0, Node.js 22.15.0, npm 10.9.2, Remotion 4.0.443, and Chrome 158.0.8127.89.

## Reproduction

Run these commands from ContentStudio with the measured pinned environment. Set the variables to your D: scratch locations. Keep Windows Chrome's executable path in the Remotion command for an offline browser setup. The synthesis command writes the measured WAV and exits nonzero when the VRAM gate fails, even when the WAV decoded successfully. The separate caption and render commands allowed continued testing of that WAV.

    & $spikePython -B scripts/spec001_voice.py synth --script fixtures/spec001/script.txt --reference "$spikeScratch/reference.wav" --model-dir "$spikeScratch/models/xtts-v2" --output "$spikeScratch/narration.wav" --metrics "$spikeScratch/synth-metrics.json" --speed 0.70
    & $spikePython -B scripts/spec001_voice.py captions --narration "$spikeScratch/narration.wav" --model-dir "$spikeScratch/models/whisper-small.en" --output "$spikeScratch/words.json" --metrics "$spikeScratch/captions-metrics.json"
    python -B scripts/spec001_render.py render --engine remotion --browser-executable $spikeChrome --narration "$spikeScratch/narration.wav" --captions "$spikeScratch/words.json" --output "$spikeScratch/narrated-test.mp4"
    python -B scripts/spec001_render.py qa --input "$spikeScratch/narrated-test.mp4" --captions "$spikeScratch/words.json"
    python -B scripts/spec001_render.py fallback --output "$spikeScratch/captions-only.mp4"
    python -B scripts/spec001_render.py qa --input "$spikeScratch/captions-only.mp4" --captions "$spikeScratch/captions-only.words.json"

Use Python 3.11.9 with torch and torchaudio 2.8.0+cu126, Coqui TTS 0.28.0, Transformers 5.18.0, and six 1.17.0 for synthesis. The Remotion composition README includes dependency and fixture setup. Runtime packages, model files, logs and media can remain outside the repository.

## Review and integration

The render and voice branches both received fresh Standards and Spec passes before integration.

| Part | Approved tip | Local merge | Full pytest on main |
|---|---|---|---:|
| Render and captions-only fallback | 3235171 | 45e4c53 | 27 passed |
| Voice and CPU captions spike | a25091b | 5bbcb6d | 64 passed |

The render reviews led to shared caption-frame scheduling, tests that inspect actual gold highlights and the published timing file, and a decoded equal-duration collision regression. The voice reviews led to CLI tests that catch bypasses of either VRAM check and verify fail-closed timing export even when NumPy is unavailable in the test runner. The first standalone CLI workers could not provision a Windows shell. Native Codex Desktop workers reused the two isolated worktrees and provided the recorded reviews and fixes.

SPEC-002 planning is next. The owner approved BlogKit-based Blog export as a fifth pack for SPEC-003.
