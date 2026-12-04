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
| **Frontend UI** | `React 19` + `Vite` + `Tailwind` (`BoardUI` / `[local path]` Studio v8 tokens) | Responsive Bento UI (`1440 / 768 / 390`), 1-click key-free Live Demo mode |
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

## 4. Design System & UI/UX Direction (From `[local path]` Studio v8 + `impeccable` + `BoardUI`)
Port clean visual craft without copying any personal data from `[local path]`:
- **Shell & Grid:** Open top breathing space + **left `58px` 1.5px-stroke SVG micro-rail** (`Studio`, `Queue/Specs`, `Packs`, `Analytics`, `Evidence`) + **12-column Bento grid** (`18px` outer / `10px` inner concentric radius).
- **Hierarchy & Anti-Bloat:** 4-tier theme-adaptive text luminance (`--text-1..4`), strict 3-data-point resting rows (`[Status]` + `[Title]` + `[Action]`), and progressive disclosure (long specs/transcripts behind expandable panels or `ⓘ` popovers).
- **UI/UX Verification:** Playwright tests at `1440px`, `768px`, and `390px` verifying keyboard navigation (`J/K`), zero horizontal overflow, zero `pageerror`, and zero HTTP `>=400`.
- **90-second key-free judge flow:** Load a sample topic and source notes, choose a hook and angle, edit and approve the starter storyboard, and preview matching captions-only media. Inspect five exports and sample retention feedback. For an edited storyboard without matching media, display its updated beat preview and label the pre-rendered clip as a sample.
