# Core Architecture, High-Level Specs & Design System

## 1. End-to-End Architecture

```mermaid
flowchart LR
    In["Topic + source notes + retention insights"] --> Hook["Hook candidates and rubric"]
    Hook -->|"Gate 1: Pick hook and angle"| Script["Script and storyboard compiler"]
    Script -->|"Gate 2: Approve storyboard"| Preview["Approval receipt and matching captions-only preview"]
    Preview -->|"Gate 3: Approve exact media"| Pack["Shorts / Reels / Threads / X / Blog"]
    Pack -->|"Published item and export identity"| DB["SQLite retention analytics from CSV/JSON"]
    DB -->|"Retention insights for next hooks"| Hook
```

---

## 2. MVP implementation stack
| Layer | Tool / Library | Purpose |
|---|---|---|
| **Backend API & State** | `FastAPI` + `Pydantic` + `SQLite WAL` | Task revisions, approval receipts, idempotency, audit events, and analytics storage. |
| **Editorial workflow** | Python task service | Deterministic rubric, storyboard compilation, and explicit human approvals. |
| **Demo media** | `FFmpeg` + `FFprobe` | One pre-rendered captions-only clip from the approved demo story, `1080×1920`, with generated audio at `−16 LUFS`. |
| **Local media spike** | `XTTS-v2`, `faster-whisper`, `Remotion`, and `FFmpeg` | Local experiment. XTTS-v2 exceeded the tested hardware cap. [Spike evidence](codex-evidence/SPEC-001-spike.md) |
| **Frontend UI** | `React 19` + `Vite` + `Tailwind` (planned) | Responsive studio UI (`1440 / 768 / 390`), key-free demo mode |
| **Verification & Tracing** | `pytest` + `Playwright` + `Langfuse`/`LangSmith` (optional) | 4-layer gate, failure taxonomy, trace export |

---

## 3. High-Level Specs (`SPEC-001` → `SPEC-006`)

| Spec | Scope | Primary Lifecycle Stages | Model / Effort |
|---|---|---|---|
| **SPEC-001** | **Local Voice (`XTTS-v2`), `faster-whisper` & `Remotion`/`FFmpeg` Render Spike** | `Understand`, `Plan`, `Build`, `Test` | `high` (VRAM `<4 GB`, chunking, QA checks) |
| **SPEC-002** | **Hook rubric, storyboard, approval receipt, and matching demo preview fixture** | `Plan`, `Build`, `Test` | `high` (invariants, revision invalidation, idempotency) |
| **SPEC-003** | **Final preview approval and five-channel export (`YT Shorts / IG Reels / Threads / X / Blog`)** | `Build`, `Test`, `Review` | `medium` (templates, formatting constraints, ZIP manifest) |
| **SPEC-004** | **Analytics CSV/JSON Ingest & Retention-to-Hook Feedback Loop** | `Build`, `Test`, `Review` | `medium` / `high` (CSV parsing, published item linkage, hook-retention correlation) |
| **SPEC-005** | **React Bento Studio UI & Key-Free Live Demo Mode + Playwright E2E** | `Build`, `Test`, `Review`, `Document` | `low`/`medium` (components); `high` (state + E2E QA) |
| **SPEC-006** | **Scheduled checks, release verification and live deploy** | `Ship`, `Automate`, `Document` | `medium` (CI/deploy); `high` (security & Evidence Pack) |

---

Run CI and media tests with FFmpeg and FFprobe from the first public PR. Use `@codex review` on public spec PRs. The key-free demo uses the approved fixture path. LangGraph, Postgres, and hosted inference are future extensions.

## 4. Design System & UI/UX Direction

The planned studio UI uses these design goals.
- **Shell & Grid:** Open top breathing space + **left `58px` 1.5px-stroke SVG micro-rail** (`Studio`, `Queue/Specs`, `Packs`, `Analytics`, `Evidence`) + **12-column Bento grid** (`18px` outer / `10px` inner concentric radius).
- **Hierarchy & Anti-Bloat:** 4-tier theme-adaptive text luminance (`--text-1..4`), strict 3-data-point resting rows (`[Status]` + `[Title]` + `[Action]`), and progressive disclosure (long specs/transcripts behind expandable panels or `ⓘ` popovers).
- **UI/UX Verification:** Playwright tests at `1440px`, `768px`, and `390px` verifying keyboard navigation (`J/K`), zero horizontal overflow, zero `pageerror`, and zero HTTP `>=400`.
- **90-second key-free judge flow:** Load a sample topic and source notes, choose a hook and angle, edit and approve the starter storyboard, and preview matching captions-only media. Inspect five exports and sample retention feedback. For an edited storyboard without matching media, display its updated beat preview and label the pre-rendered clip as a sample.

## 5. Repository structure for the local release

| Where | Responsibility |
|---|---|
| `contentstudio/storyboard.py` | Source validation, hook scoring, and deterministic storyboard compilation. |
| `contentstudio/tasks.py` | State transitions, revisions, approvals, and audit events. Callers use `TaskService` for those decisions. |
| `contentstudio/api.py`, `contentstudio/preview.py` | HTTP transport and matching approved media to the current receipt. A verified clip without a current binding can appear only as a labeled sample. |
| `scripts/`, `contentstudio/data/`, `fixtures/` | Render, QA, and evidence entry points. Keep the packaged judge fixture separate from inputs used only by the media experiments. |
| `tests/`, `specs/`, `docs/` | Repeatable checks, product acceptance criteria, and operator guidance. Start with the [release brief](RELEASE_BRIEF.md) and the [Codex Evidence Pack](codex-evidence/README.md). |

The local release should drive the authored fixture through real loopback HTTP, obtain an approval receipt, then run the existing renderer and media checks. Verify that an approved revision produces a matching preview and a later edit invalidates the old binding. Keep approvals in the task database and resume notes in the evidence pack. Use the full locked suite as the shared code check after the uv environment is reproducible. A wrapper or CI job can call the same sequence once there are stable commands to share.

## 6. Upstream design research

**Keep time and review evidence with the storyboard.** LangChain’s Design Agent uses a storyboard and animatic before production, and its film-breakdown skill reviews time-coded reference frames. For ContentStudio, the next useful trial is one owned or cleared vertical sample with a compact beat sheet. Compare the opening, payoff, and close at the same timestamps. Keep the human review for pacing and clarity and use the existing QA for duration, dimensions, encoded audio, and caption coverage. [Design Agent workflow](https://github.com/langchain-ai/design-agent/blob/main/instructions.md) · [Film breakdown skill](https://github.com/langchain-ai/design-agent/blob/main/skills/film-breakdown/SKILL.md)

**Give workers the relevant files and a real verification target.** LangChain routes jobs to specific skills, stores long results outside the lead’s prompt, and separates render checks from creative review. Lydia Hallie’s article emphasizes a small always-loaded instruction file, repeatable checks, fresh review, and a coordinator that tracks the work. Apply that here through scoped briefs, the existing specs and evidence, and a clean-checkout release review. [Design Agent architecture](https://github.com/langchain-ai/design-agent/blob/main/docs/architecture/README.md) · [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/)

**Keep expansion tied to a demonstrated need.** A single checked-in style preset can become the source of truth when a second authored composition needs the same fonts, colors, or caption styling. Try HyperFrames when a concrete motion deliverable exceeds the current renderer. Consider a browser QA toolkit when the studio UI has a running end-to-end route. Revisit a separate orchestration service if repo-local handbacks become hard to resume at the volume of work being run. [Design Agent brand workflow](https://github.com/langchain-ai/design-agent/blob/main/docs/customization.md) · [HyperFrames](https://github.com/heygen-com/hyperframes) · [gstack QA](https://github.com/garrytan/gstack/tree/main/qa) · [Paperclip](https://github.com/paperclipai/paperclip)
