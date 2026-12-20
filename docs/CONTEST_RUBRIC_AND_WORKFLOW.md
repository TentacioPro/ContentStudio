# Contest Rubric, 8-Stage Lifecycle & Sprint Engineering Rules

This is the longer-term engineering workflow. The [release brief](RELEASE_BRIEF.md) sets the current submission scope and first verification gate. The [stage scorecard](codex-evidence/STAGE_SCORECARD.md) records implemented and pending work.

## 1. Official GFG × OpenAI Scoring Criteria (100 Points)

| Criterion | Points | What `ContentStudio` shows |
|---|---:|---|
| **Lifecycle Coverage & Depth** | **30** | Explicit artifacts across all **8 official stages**: `Understand, Plan, Build, Test, Review, Document, Ship, Automate`. |
| **Codex Capability Use & Fit** | **25** | `AGENTS.md`, isolated git worktrees per spec, Codex Desktop workers, skills recorded per session, and fresh-context spec and standards reviews. The local skill copies are not bundled here. No pull request used `@codex review`. |
| **Model & Reasoning-Effort Discipline** | **20** | Deliberate routing (`high` for architecture/specs/concurrency/security/review; `medium` for API/pipeline/tests; `low` for UI copy/fixtures) logged via `scripts/codex_evidence.py`. |
| **Working Result & Engineering Craft** | **15** | Repeatable, key-free judge walkthrough as a runnable release or live URL, backed by loopback tests and encoded media checks. |
| **Problem Worth Solving & Originality** | **10** | Creator control over source-based hooks and storyboard approval, with a matching preview and a planned retention feedback loop. |

---

## 2. The 12 `agent-engine` Sprint Principles (Operating OS)
1. **Spec-to-TDD first:** Every spec defines `Goal`, `Non-goals`, `Interfaces`, `Invariants`, `Tempting but wrong`, and `Acceptance tests` (red first) before editing `src/`.
2. **1 worker = 1 skill = 1 output:** Never dump 20 skills into one worker prompt.
3. **Fresh context per task:** Orchestrator decomposes; each worker starts clean from `SPEC-NNN.md`.
4. **1 task = 1 branch = 1 worktree:** Parallel work only on disjoint file sets (`max 3–5` subagents).
5. **Model & reasoning-effort discipline:** `PLAN` in `high`, `IMPLEMENT` in `medium`/`low`, `REVIEW` in `high`.
6. **Two-stage review:** Spec compliance first, then code quality (plus `@codex review` on GitHub PRs and screenshot QA on UI).
7. **Bounded retries:** Max `3` repair attempts before escalating to owner (`Needs you`).
8. **Hash-chained audit:** Canonical UTF-8/LF SHA-256 `spec_hash` & `output_hash` + append-only event log.
9. **Task / Run / Attempt separation + idempotency keys:** Retries never duplicate renders or analytics rows.
10. **Curator-gated learning (`Knowledge Factory`):** Workers flag missing rules/bugs; Curator + human review promotes verified lessons into `.agents/skills/` (never chaotic worker self-edits).
11. **2% instruction budget:** Keep `AGENTS.md` lean; load `SKILL.md` only on demand.
12. **4-Layer Full-Stack Gate (`scripts/gate.py`):** Fixes the unit-test-only blind spot from `agent-engine`.

---

## 3. Upgraded 4-Layer Verification Gate
These four layers describe the complete studio. The release brief defines the checks for the current artifact.
1. **Layer 1 — Unit, Schema & Concurrency (`pytest` / `vitest`):** Storyboard bounds, *Hooked* rubric validation, CSV analytics parser, idempotency keys, secret redaction.
2. **Layer 2 — Live API & Pipeline Integration (`pytest`):** Real FastAPI + SQLite WAL integration tests (no mocked DBs) + 4 behavioral eval patterns (tool choice/order, state outcome, multi-turn revision invalidating stale approvals, worker handoffs) + deterministic `FFmpeg`/`Remotion` video QA (duration, resolution `1080×1920`, `-16 LUFS` non-silent audio).
3. **Layer 3 — Playwright UI and network tests (planned):** Ephemeral local server, `1440px` / `768px` / `390px` viewports, no unexpected browser or HTTP errors, no horizontal overflow, and a 90s judge flow with screenshots and traces once the UI lands.
4. **Layer 4 — Static Hygiene, Security & Codex Evidence Pack:** `ruff`, `pyright`, `tsc`/`eslint`, secret scan over `docs/codex-evidence/`, and running `python scripts/codex_evidence.py` to refresh `TIMELINE.json` & `TIMELINE.md`.

---

## 4. Eight Official Stages Checklist (Google Form Alignment)
1. **Understand** → `CONTEXT.md`, hardware/TTS spike, competitive/design research.
2. **Plan** → `specs/SPEC-001` and `SPEC-002`, red tests, and SHA-256 spec hashes. `SPEC-003` to `SPEC-006` are outlined, not written.
3. **Build** → Scoped worktrees and branches, one brief per worker.
4. **Test** → `pytest`, real loopback HTTP, and encoded video checks. Playwright and a single `scripts/gate.py` are planned.
5. **Review** → Fresh-context Codex spec and standards reviews before each local merge, then a clean-checkout release review.
6. **Document** → `README.md`, setup guides, `docs/codex-evidence/PROMPTS.md`, `STAGE_SCORECARD.md`, `sessions/`.
7. **Ship** → A key-free live URL or runnable release with clean-checkout instructions. [Organizer rules](https://www.geeksforgeeks.org/build-with-codex-access-code#build-challenge)
8. **Automate** → The release packaging script and the evidence exporter. The [stage scorecard](codex-evidence/STAGE_SCORECARD.md) records the state of hosted CI.
