# 8-Stage Codex Lifecycle Scorecard

| Stage | Status | Primary Evidence / Files | Codex Capabilities & Surfaces | Model & Effort Used |
|---|---|---|---|---|
| **1. Understand** | `in_progress` | `AGENTS.md`, `docs/codex-evidence/`, `[local path]`, `scripts/codex_evidence.py` | Skills discovery (`skills.sh`), codebase/hardware audit (`RTX 3050 4 GB`), evidence-pipeline setup | `high` (framing, privacy & scope cut) |
| **2. Plan** | `in_progress` | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md) and [planning digest](sessions/2026-12-03-SPEC-001-plan-coordinator.md). Owner approval pending. | Codex Desktop, repo skills, canonical SHA-256 | High requested. Effective setting unverified. |
| **3. Build** | `pending` | `src/`, `remotion/`, `scripts/` | Worktrees, `.agents/skills/`, Codex Desktop/CLI | `medium` / `low` |
| **4. Test** | `pending` | `tests/`, `scripts/gate.py` | `test-driven-development`, `webapp-testing`, Playwright traces | `medium` / `high` |
| **5. Review** | `pending` | GitHub PRs with `@codex review` | `code-review`, `@codex review`, fresh-context diff + screenshot QA | `high` |
| **6. Document** | `pending` | `README.md`, `docs/codex-evidence/` | `codex_evidence.py`, sanitized session digests | `low` / `medium` |
| **7. Ship** | `pending` | Live URL + tagged release | Live smoke check (key-free), clear setup instructions | `medium` |
| **8. Automate** | `pending` | `.github/workflows/ci.yml`, scheduled checks | GitHub Actions, scheduled fixture & evidence verification | `low` / `medium` |
