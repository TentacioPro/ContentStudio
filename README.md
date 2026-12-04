# ContentStudio

**Local-first AI Content Creator & Management Studio** — built solo across all 8 OpenAI Codex lifecycle stages for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Key Links (Submission Pack)
- **Codex Evidence Pack:** [`docs/codex-evidence/README.md`](docs/codex-evidence/README.md)
- **Lifecycle Scorecard:** [`docs/codex-evidence/STAGE_SCORECARD.md`](docs/codex-evidence/STAGE_SCORECARD.md)
- **Prompts & Goals Log:** [`docs/codex-evidence/PROMPTS.md`](docs/codex-evidence/PROMPTS.md)
- **Session Timeline & Model Discipline:** [`docs/codex-evidence/TIMELINE.md`](docs/codex-evidence/TIMELINE.md)
- **Live URL / Release:** *(TBD at Ship stage — Step `SPEC-006`)*

## Current Milestone

SPEC-001 verified a captions-only FFmpeg fallback for the key-free demo. The XTTS-v2 hardware run exceeded the strict 3.8 GB whole-device VRAM limit. [Spike measurements](docs/codex-evidence/SPEC-001-spike.md) · [Render and fallback commands](remotion/spec001/README.md)

## Planned Architecture (MVP)
1. **Trend, Niche & *Hooked* Trigger Gate:** Skill-guided ideation + human selection (blocks generic AI slop).
2. **Script & Storyboard Compiler:** Deterministic length, hook, and beat validation.
3. **Captions-only demo preview:** Pre-render the approved fixture with FFmpeg, generated audio, and automated media QA. Match the clip to the storyboard and its source snapshot before preview and export.
4. **Social and Blog Packager & Analytics Loop** — Export YouTube Shorts, Instagram Reels, Threads, X, and a BlogKit-based Blog pack. Ingest YouTube Studio and Instagram Insights data to feed winning retention hooks back into ideation.
5. **Key-Free Live Demo Mode:** Lets reviewers test the entire ideation → *Hooked* critique → storyboard → export packs → analytics optimization loop in the browser with zero paid API keys or GPU required.

## Quick Verification (Current Stage)
```powershell
python -m pytest -q
python scripts/codex_evidence.py
```
