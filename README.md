# ContentStudio

Short-video drafts can lose their source trail as a hook changes, a storyboard gets edited, and a preview gets rendered. ContentStudio keeps those decisions together: it scores sourced hook candidates, asks the creator to choose an angle, enforces explicit storyboard approval with a SHA-256 receipt, and produces a preview bound to the exact storyboard and sources the creator approved.

---

## Quick Navigation Guide

| Looking for… | Go straight here |
|---|---|
| **Try the `v0.1.0` Judge Walkthrough (30s)** | [Run the judge walkthrough](#run-the-judge-walkthrough) · [Runnable `v0.1.0` Release](https://github.com/TentacioPro/ContentStudio/releases/tag/v0.1.0) |
| **Codex Evidence Pack (All 8 Stages Done)** | [Codex Evidence Pack Index](docs/codex-evidence/README.md) · [8-Stage Scorecard](docs/codex-evidence/STAGE_SCORECARD.md) · [34-Session Timeline](docs/codex-evidence/TIMELINE.md) · [61 Session Digests](docs/codex-evidence/sessions/) |
| **Architecture, Specs & Acceptance Criteria** | [Architecture & Specs](docs/ARCHITECTURE_AND_SPECS.md) · [SPEC-001](specs/SPEC-001-voice-and-render-spike.md) · [SPEC-002](specs/SPEC-002-storyboard-and-hook-gates.md) |
| **Sample Outputs & Local Studio Preview** | [Sample Visual Outputs](#sample-visual-outputs) · [Studio & Media Lab R&D Digest](docs/codex-evidence/sessions/2026-12-20-studio-and-media-lab-rd.md) |
| **Engineering Milestone, CI & Agent Rules** | [Build Milestone](docs/BUILD_MILESTONE.md) · [Release Notes](docs/RELEASE_NOTES.md) · [GitHub Actions CI](.github/workflows/ci.yml) · [AGENTS.md](AGENTS.md) |

---

## Run the judge walkthrough

On Windows, install Python 3.11, `uv`, and an FFmpeg build that includes FFprobe. Make sure all four commands are available on your `PATH`. The first dependency sync needs access to the package index. The walkthrough runs locally and uses a bundled authored fixture, a temporary SQLite database, and synthetic audio. It requires **no API keys, GPU, or local model**.

Extract `ContentStudio-v0.1.0.zip` and open PowerShell in the `ContentStudio-v0.1.0` folder (or open PowerShell in the root of this Git checkout):

```powershell
uv sync --locked --python 3.11
uv run --locked --python 3.11 python -m scripts.spec002_walkthrough --output-dir judge.local.preview
```

1. Review the sourced hook, its score, and the proposed angle. Enter `y` to select it.
2. Review the four compiled beats and the edited closing line. Enter `y` to approve the displayed storyboard hash.
3. When the CLI prints **Approved preview**, open `judge.local.preview/demo.mp4`. The sidecars record timed caption words and the storyboard, source snapshot, and MP4 hashes.

Approval advances the task revision while preserving the approved storyboard hash. Press Enter to decline either confirmation. Use a new output directory for each run.

A fresh-context reviewer completed the first preview in **31.44 seconds** after the locked sync, including both confirmations. [Goldfish verification](docs/codex-evidence/sessions/2026-12-19-worker-3-goldfish.md)

---

## Sample Visual Outputs

### 1. Frozen `v0.1.0` Judge Walkthrough Output (`dist/demo.mp4`)

Deterministic 36-second 1080 × 1920 captions-only MP4 bound to approval revision 4 (`−16.01 LUFS`, `0` freeze/black, verified by FFprobe and `SHA256SUMS.txt` in the `v0.1.0` release):

![v0.1.0 approved captions-only demo triptych: opening, midpoint, and closing frames](docs/images/v010-demo-triptych.png)

### 2. Post-`v0.1.0` Local Studio & Media Lab R&D Preview *(not bundled in frozen `v0.1.0` tag)*

Built locally on top of ContentStudio's `SPEC-002` FastAPI approval/audit service and documented in the [Studio & Media Lab R&D Digest](docs/codex-evidence/sessions/2026-12-20-studio-and-media-lab-rd.md):

- **Three visual rendering worlds (`1080 × 1920 @ 30fps`)** paired with medium-native scripts, multi-voice casting, real CC0 foley, and dual `check.py` + `audio_qa.py` (`9.35 / 10`, `0 FAILs`) verification — Dry-Erase Whiteboard (`wb.js`), Sunlit Dot-Grid Sketchnote, and WebGL2 3-Plate Halftone Risograph (`riso.js`):

![Three rendered visual worlds: Whiteboard wb.js with physical felt eraser, Sunlit Dot-Grid Sketchnote, and WebGL2 3-Plate Risograph](docs/images/v8-styles-triptych.png)

- **Browser Studio Interface (Light Mode)** — 6-stage End-to-End Pipeline Hub with Blog URL ingestion, Named Agent Profiles & In-App Producer, and 6-Axis Reviewer with live `audio_qa.py` acoustic diagnostics:

![Studio Home 6-stage pipeline hub and blog URL intake](docs/images/studio-home-pipeline.png)

![Studio Named Agent Profiles and In-App Producer](docs/images/studio-profiles-producer.png)

![Studio 6-Axis Reviewer with 9.35/10 Acoustic and Foley QA diagnostics](docs/images/studio-reviewer-acoustic-qa.png)

---

## What `v0.1.0` includes

- A deterministic 36-second storyboard from the authored fixture, with source references, a selected hook and angle, and an authored closing edit.
- A local FastAPI + SQLite API (`contentstudio/`) that stores revisions, checks hashes at approval, and issues an approval receipt.
- A 1080 × 1920 captions-only MP4 with timed words, synthetic audio, and an FFmpeg-verified binding to the approved storyboard.
- A locked `uv` environment (`uv.lock`), GitHub Actions CI (`.github/workflows/ci.yml`), evidence verifier (`scripts/check_evidence.py`), and `203` automated tests.

The browser studio, social and blog exports, analytics, and multi-engine visual rendering are local post-`v0.1.0` R&D kept outside the frozen `v0.1.0` judge package. See [Architecture & Specs](docs/ARCHITECTURE_AND_SPECS.md) for current scope boundaries.

---

## Codex Evidence Pack & Verification

- [Codex Evidence Pack](docs/codex-evidence/README.md) — full audit index for the GeeksforGeeks × OpenAI Build with Codex challenge
- [8-Stage Lifecycle Scorecard](docs/codex-evidence/STAGE_SCORECARD.md) — `Understand, Plan, Build, Test, Review, Document, Ship, Automate` (all 8 stages verified `done`)
- [Release Notes & Checksums](docs/RELEASE_NOTES.md) · [Build Milestone](docs/BUILD_MILESTONE.md) · [Agent Instructions](AGENTS.md)

### Run the local API

```powershell
uv run --locked --python 3.11 python -m contentstudio.api --db contentstudio.local.sqlite3
```

To render an approved task, pass the database path, task ID, and output path to the renderer:

```powershell
uv run --locked --python 3.11 python -m scripts.spec002_demo --db <approved database> --task-id <id> --output <mp4>
```

### Run the test suite & evidence verifier

```powershell
uv run --locked --python 3.11 pytest -q tests/test_spec002_tasks_http.py
uv run --locked --python 3.11 pytest -q
uv run --locked --python 3.11 python -m scripts.check_evidence
```

---

## License

ContentStudio's own code and documentation are released under the [MIT License](LICENSE). Dependencies keep their own licenses. The optional Remotion composition in `remotion/spec001` uses Remotion, which has [its own license terms](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md). The judge walkthrough does not use Remotion.
