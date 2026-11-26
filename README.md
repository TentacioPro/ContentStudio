# ContentStudio

**Local-first AI Content Creator & Management Studio** — built solo across all 8 OpenAI Codex lifecycle stages for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Key Links (Submission Pack)
- **Codex Evidence Pack:** [`docs/codex-evidence/README.md`](docs/codex-evidence/README.md)
- **Lifecycle Scorecard:** [`docs/codex-evidence/STAGE_SCORECARD.md`](docs/codex-evidence/STAGE_SCORECARD.md)
- **Prompts & Goals Log:** [`docs/codex-evidence/PROMPTS.md`](docs/codex-evidence/PROMPTS.md)
- **Session Timeline & Model Discipline:** [`docs/codex-evidence/TIMELINE.md`](docs/codex-evidence/TIMELINE.md)
- **Live URL / Release:** *(TBD at Ship stage — Step `SPEC-006`)*

## Planned Architecture (MVP)
1. **Trend, Niche & *Hooked* Trigger Gate:** Skill-guided ideation + human selection (blocks generic AI slop).
2. **Script & Storyboard Compiler:** Deterministic length, hook, and beat validation.
3. **Local Voice & Video Engine (`RTX 3050 4 GB`):** English `XTTS-v2` voice cloning + `FFmpeg` SFX mix + `faster-whisper` word timestamps + `Remotion` `1080×1920` render + automated QA validator.
4. **4-Channel Packager & Analytics Loop:** Exports YouTube Shorts, Instagram Reels, Threads, and X bundles, and ingests real YT/IG CSV exports to feed winning retention hooks back into Stage 1.
5. **Key-Free Live Demo Mode:** Lets reviewers test the entire ideation → *Hooked* critique → storyboard → 4-channel pack → analytics optimization loop in the browser with zero paid API keys or GPU required.

## Quick Verification (Current Stage)
```powershell
python -m pytest -q
python scripts/codex_evidence.py
```
