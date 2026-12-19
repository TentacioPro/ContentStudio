# ContentStudio

**Local-first AI Content Creator & Management Studio** for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Key Links (Submission Pack)
- **Codex Evidence Pack:** [`docs/codex-evidence/README.md`](docs/codex-evidence/README.md)
- **Lifecycle Scorecard:** [`docs/codex-evidence/STAGE_SCORECARD.md`](docs/codex-evidence/STAGE_SCORECARD.md)
- **Prompts & Goals Log:** [`docs/codex-evidence/PROMPTS.md`](docs/codex-evidence/PROMPTS.md)
- **Session Timeline & Model Discipline:** [`docs/codex-evidence/TIMELINE.md`](docs/codex-evidence/TIMELINE.md)
- **Live URL / Release:** Local walkthrough below. Public release pending.

## Current Milestone

SPEC-001 verified the captions-only FFmpeg fallback. The XTTS-v2 hardware run exceeded the strict 3.8 GB whole-device VRAM limit. [Spike measurements](docs/codex-evidence/SPEC-001-spike.md) · [Render and fallback commands](remotion/spec001/README.md)

SPEC-002 is complete. The local service records human hook selection and storyboard approval, compiles a deterministic storyboard, and issues a receipt for the approved revision. The FFmpeg command renders the matching captions-only demo from that receipt. [SPEC-002](specs/SPEC-002-storyboard-and-hook-gates.md) · [Verification evidence](docs/codex-evidence/STAGE_SCORECARD.md)

## Run the judge walkthrough

Install Python 3.11, uv, FFmpeg, and FFprobe, and make sure they’re on your PATH. Run these commands from the repo root in PowerShell.

```powershell
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m scripts.spec002_walkthrough --output-dir judge.local.preview
```

1. Review the suggested hooks, sources, and angle. Enter `y` to choose the walkthrough’s hook.
2. Read the compiled storyboard and its edited closing beat. Enter `y` to approve the displayed revision and hash.
3. When the CLI shows **Approved preview**, open the MP4 from the output location it prints. Its two sidecars contain the timed captions and the storyboard, source, and media hashes.

Each run starts with an empty temporary SQLite database and uses the bundled authored fixture. Press Enter to decline either prompt. Choose a new output directory each time. The generated clip uses a synthetic audio bed and requires no API keys or local model.

[Walkthrough commands and clean-checkout verification](docs/codex-evidence/sessions/2026-12-19-worker-2-judge-walkthrough.md)

## Run the local API

```powershell
uv run --locked --python 3.11 python -m contentstudio.api --db contentstudio.local.sqlite3
```

To render a task you already approved, pass its database path, task ID, and MP4 path to the lower-level renderer.

```text
uv run --locked --python 3.11 python -m scripts.spec002_demo --db <approved database> --task-id <id> --output <mp4>
```

## Planned Architecture (MVP)
1. **Trend, Niche & *Hooked* Trigger Gate:** Skill-guided ideation + human selection (blocks generic AI slop).
2. **Script & Storyboard Compiler:** Deterministic length, hook, and beat validation.
3. **Captions-only demo preview:** Pre-render the approved fixture with FFmpeg, generated audio, and automated media QA. Match the clip to the storyboard and its source snapshot before preview and export.
4. **Social and Blog Packager & Analytics Loop** — Export YouTube Shorts, Instagram Reels, Threads, X, and a BlogKit-based Blog pack. Ingest YouTube Studio and Instagram Insights data to feed winning retention hooks back into ideation.
5. **Key-Free Live Demo Mode:** Lets reviewers test the entire ideation → *Hooked* critique → storyboard → export packs → analytics optimization loop in the browser with zero paid API keys or GPU required.

## Quick Verification (Current Stage)
```powershell
uv run --locked --python 3.11 pytest -q tests/test_spec002_tasks_http.py
uv run --locked --python 3.11 pytest -q
```

The [Evidence Pack](docs/codex-evidence/README.md) describes how to refresh the sanitized Codex timeline.
