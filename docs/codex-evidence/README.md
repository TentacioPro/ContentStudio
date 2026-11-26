# Codex Evidence Pack — ContentStudio

This folder is the auditable **Codex Evidence Pack** for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Quick Audit Index
| Artifact | What It Proves |
|---|---|
| [STAGE_SCORECARD.md](STAGE_SCORECARD.md) | Coverage across all **8 official stages**: `Understand, Plan, Build, Test, Review, Document, Ship, Automate` |
| [PROMPTS.md](PROMPTS.md) | Goal prompts, spec prompts, and review prompts with model & reasoning effort |
| [TIMELINE.md](TIMELINE.md) & [TIMELINE.json](TIMELINE.json) | Auto-extracted time spent, active build windows, token usage, and model/effort routing from Codex session logs + Git commits |
| [sessions/](sessions/) | Redacted session digests (zero PII, zero secrets, zero employer data) |

## 8-Stage Coverage Summary
1. **Understand:** Demand/feasibility spikes, hardware baseline (`RTX 3050 4 GB` English `XTTS-v2`), and `AGENTS.md` setup.
2. **Plan:** Hashed specs (`specs/SPEC-001`..`SPEC-00N`) with red acceptance tests before `src/`.
3. **Build:** Scoped branches/worktrees using `.agents/skills/`.
4. **Test:** 4-layer gate (`pytest` unit → real HTTP API → Playwright `1440/768/390` E2E → video/static/secret checks).
5. **Review:** PRs with `@codex review` + fresh-context diff checks.
6. **Document:** Architecture, setup, and live evidence sync.
7. **Ship:** Live key-free URL + runnable local release.
8. **Automate:** GitHub Actions CI + scheduled `codex_evidence.py` & fixture-health verification.
