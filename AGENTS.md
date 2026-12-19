# AGENTS.md — ContentStudio

**Challenge:** GeeksforGeeks × OpenAI *Build with Codex* (1-Month Challenge, `2026-11-21` → `2026-12-21`).  
**Goal:** A local-first short-form **Content Creator & Management Studio** with human editorial gates, a captions-only FFmpeg demo after the tested XTTS-v2 NO-GO, and planned YouTube Shorts, Instagram Reels, Threads, X, and Blog export packs with retention feedback.

## Hard Public-Repo & Privacy Rules
- **Public repository hygiene:** NEVER commit employer code, customer data, private audio/WAV voice samples, private analytics exports, or API keys/tokens. Keep `.env*`, `*.local.*`, `media/voice_samples/`, and `data/private_analytics/` gitignored.
- **No external auto-posting OAuth in MVP:** Export 4-channel publish bundles and ingest CSV/JSON analytics exports locally or via demo fixtures.

## Eight Codex Lifecycle Stages (Every Feature Touches These)
1. **Understand** — Demand/competitor/feasibility spikes and architectural boundaries (`specs/`).
2. **Plan** — Write `specs/SPEC-NNN-*.md` (Goal, Non-goals, Interfaces, Invariants, Acceptance tests) + canonical SHA-256 hash before editing `src/`.
3. **Build** — Implement inside scoped worktrees/branches; 1 worker = 1 skill = 1 output.
4. **Test** — 4-layer verification (`pytest` unit/concurrency → real HTTP API integration → Playwright E2E `1440/768/390` → video/static/secret checks).
5. **Review** — Fresh-context diff review + PR review using `@codex review`; cap retries at `3` before escalating to owner.
6. **Document** — Update `README.md`, `specs/`, and `docs/codex-evidence/` (`PROMPTS.md`, `STAGE_SCORECARD.md`).
7. **Ship** — Tag release, verify Live URL smoke (key-free), and attach screenshots/traces.
8. **Automate** — GitHub Actions CI + scheduled link/fixture/evidence-pack verification (`scripts/codex_evidence.py`).

## Model & Reasoning-Effort Discipline
- **`high` effort:** Architecture, `SPEC-NNN` planning, TTS/FFmpeg/Remotion invariants, security/redaction, and `@codex review`.
- **`medium` effort:** FastAPI routes, SQLite/analytics ingest, Remotion templates, and integration tests.
- **`low` effort:** Static fixtures, UI copy/tokens, formatting, and routine doc sync.

## Codex Evidence Pack checkpoint
- For each project task, add a sanitized prompt entry and a session digest under `docs/codex-evidence/`. Record the stage, scope, base or resulting commit, tool and surface, model and effort when verified, commands, outcome, and next check. Record incomplete or interrupted runs with their last verified step.
- HQ records each worker brief, handback, accepted decision, and independent verification. Attribute each contribution to its actual tool and mark unavailable model or effort metadata.
- Update the stage scorecard at each milestone. Refresh `TIMELINE.json` and `TIMELINE.md` with `uv run --locked python scripts/codex_evidence.py --codex-root <approved-rollout-directory>` once the lockfile and scoped rollout input are available. Preserve the last generated snapshot until a scoped refresh can include its evidence.
