# 8-Stage Codex Lifecycle Scorecard

| Stage | Status | Primary Evidence / Files | Codex Capabilities & Surfaces | Model & Effort Used |
|---|---|---|---|---|
| **1. Understand** | `in_progress` | [SPEC-001 hardware decision](SPEC-001-spike.md) and `CONTEXT.md` | Scoped hardware feasibility evidence, local GPU benchmark | `high` on the hardware worker |
| **2. Plan** | `in_progress` | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md), [SPEC-002](../../specs/SPEC-002-storyboard-and-hook-gates.md). Revised SPEC-002 draft awaits owner approval for the matched demo fixture and downstream receipt. | Codex Desktop, repository skills, canonical SHA-256, owner approval | High requested for SPEC-001 and SPEC-002 planning |
| **3. Build** | `in_progress` | `scripts/spec001_voice.py`, `scripts/spec001_render.py`, `remotion/spec001/` | Two isolated worktrees on D:, native Codex Desktop workers, test-first work | `high` for audio and render invariants |
| **4. Test** | `in_progress` | [SPEC-001 spike](SPEC-001-spike.md). 64 tests on `main` plus real CUDA, CPU caption, Remotion and FFmpeg checks. | Targeted red/green tests and encoded media checks | `high` for local pipeline validation |
| **5. Review** | `in_progress` | [SPEC-001 review and merge evidence](SPEC-001-spike.md) | Fresh Standards and Spec reviews, targeted mutation tests, local merge gates | `high` |
| **6. Document** | `in_progress` | [Spike report](SPEC-001-spike.md), [session digests](sessions/), [prompt log](PROMPTS.md) | Evidence exporter and sanitized run digests | Worker and review effort recorded per digest |
| **7. Ship** | `pending` | Live URL + tagged release | Live smoke check (key-free), clear setup instructions | `medium` |
| **8. Automate** | `pending` | `.github/workflows/ci.yml`, scheduled checks | GitHub Actions, scheduled fixture & evidence verification | `low` / `medium` |
