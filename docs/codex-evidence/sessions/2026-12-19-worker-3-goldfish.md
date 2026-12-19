---
date: "2026-12-19"
stage: "Test, Review, Document"
spec: "SPEC-002 release candidate"
role: "fresh-context reviewer and coordinator"
candidate_commit: "c117685aa69925482b7c67d3539c4f4d258532ec"
reviewer_surface: "Codex subagent"
reviewer_model: "gpt-6.2-sol"
reviewer_effort: "high"
reviewer_model_effort_source: "Inherited from the HQ session"
coordinator_surface: "Codex Desktop"
coordinator_model: "gpt-6.2-sol"
coordinator_effort: "high"
coordinator_model_effort_source: "Codex Desktop HQ thread metadata"
raw_log: null
---

# December 19 · Worker 3 Goldfish review

**PASS** on `c117685`. The fresh reviewer followed the README from a pristine detached checkout, confirmed the sourced hook and storyboard at separate prompts, and got a matching **Approved preview**. Setup took **3.620 s**. From walkthrough launch to exit with the first approved MP4 and sidecars took **31.438 s**.

## Review scope

The reviewer started without the HQ conversation. Its three inputs were the public README, the clean candidate checkout, and the Codex Evidence Pack index. It followed the README's commands without changing tracked files. Python 3.11.9, uv 0.13.5, and FFmpeg/FFprobe 9.1 were already installed. The timed setup started with an empty checkout-local uv cache and no project venv. The walkthrough measurement includes reading both prompts and supplying two separate `y` responses, including tool handoff time. Checkout creation, prerequisite installation, and independent media validation are outside those two timings.

## Reviewer handback

| Command from the candidate root | Exit and result |
|---|---|
| `uv sync --locked --python 3.11` | 0. Created the environment in 3.620 s. |
| `uv run --locked --python 3.11 python -m scripts.spec002_walkthrough --output-dir judge.local.preview` | 0. First approved preview and both sidecars in 31.438 s from launch through exit. |
| `ffprobe -v error -show_entries 'format=duration:stream=index,codec_type,codec_name,width,height,r_frame_rate' -of json 'judge.local.preview/demo.mp4'` | 0. 36.000 s, 1080 × 1920, H.264 at 24 fps with AAC audio. |
| `ffmpeg -hide_banner -v error -xerror -i 'judge.local.preview/demo.mp4' -map 0:v:0 -map 0:a:0 -f null -` | 0. Full audio and video decode in 1.882 s, measured separately. |
| `(Get-FileHash -Algorithm SHA256 -LiteralPath 'judge.local.preview/demo.mp4').Hash.ToLowerInvariant()` | 0. The computed hash matched the CLI and `demo.asset.json`. |
| `uv run --locked --python 3.11 pytest -q tests/test_spec002_tasks_http.py` | 0. 17 passed in 3.91 s. |
| `uv run --locked --python 3.11 pytest -q` | 0. 203 passed in 82.01 s. |

Both pytest commands reported one FastAPI import deprecation warning for `opentelemetry._logs`.

The output directory contained `demo.mp4`, `demo.words.json`, and `demo.asset.json`. The reviewer checked the 86 ordered caption words from 0 to 36 s, the edited closing beat, and the matching hashes. HQ confirmed the candidate commit, clean tracked state, FFprobe format, caption count, and agreement between the generated MP4 checksum and sidecar.

| Verified against the local output | SHA-256 |
|---|---|
| Storyboard | `a47dbefdd4b27df8eaeac983e75fc09e78f25f0de3f378784ba835da8957b0ed` |
| Source snapshot | `5c2b2f5b0d0a2a6131da994f6b9d36dac3da6b24fccb04e4ea82639b1d11d54f` |
| Encoded media | `ff4ada9748b66fbf015e07733029c291faa66ea703a639385678624fd1350464` |

The reviewer flagged one wording issue. The prompt shows draft revision 3 and the success message shows approved revision 4. The approval increments the task revision and preserves the storyboard hash. The sidecars support integrity checks against the live CLI output. A standalone historical audit would also need the full receipt and source snapshot, which this walkthrough keeps in its temporary task state. Neither observation blocked the judge walkthrough.

The [release brief](../../RELEASE_BRIEF.md) records the local verdict and the remaining public release gate.
