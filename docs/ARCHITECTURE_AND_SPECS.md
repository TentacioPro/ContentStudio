# Core Architecture, High-Level Specs & Design System

## 1. End-to-End Architecture

```mermaid
flowchart LR
    In["Niche / URL / Notes + Analytics CSV"] --> Hook["1. Trend & Hooked Trigger Agent"]
    Hook -->|"Human Gate 1: Pick Hook + Angle"| Script["2. Script & Storyboard Compiler"]
    Script -->|"Human Gate 2: Approve Beats"| Audio["3. Local Voice Clone (XTTS-v2) + FFmpeg SFX"]
    Audio --> Whisper["4. faster-whisper Word Timestamps"]
    Whisper --> Render["5. Remotion 1080x1920 Render + Video QA"]
    Render -->|"Human Gate 3: Final Preview"| Pack["6. 4-Channel Export (YT / IG / Threads / X)"]
    Pack -->|"Real CSV/JSON Import"| DB["SQLite WAL / Postgres Analytics"]
    DB -->|"Retention Insights -> Next Hooks"| Hook
```

---

## 2. OSS Offloading Stack (80% Plumbing Offloaded, 20% Core Craft)
| Layer | Tool / Library | Purpose |
|---|---|---|
| **Backend API & State** | `FastAPI` + `Pydantic` + `SQLite WAL` (local) / `Postgres` (prod) | REST API, `Task/Run/Attempt` state, idempotency, CSV analytics store |
| **Agent Orchestration** | `LangGraph` + `.agents/skills/` | Stateful Hook → Script → QA loop with mandatory human interrupt gates |
| **Local Voice & Captions** | `XTTS-v2` (FP16/INT8, `<=3.5 GB` VRAM, chunked `<=20` words) + `faster-whisper` | Zero-shot English voice clone + exact word-level caption timing |
| **Video & Audio Engine** | `Remotion` + `FFmpeg` | Deterministic `1080×1920` template render, SFX mixing, `-16 LUFS` audio normalization |
| **Frontend UI** | `React 19` + `Vite` + `Tailwind` (`BoardUI` / `[local path]` Studio v8 tokens) | Responsive Bento UI (`1440 / 768 / 390`), 1-click key-free Live Demo mode |
| **Verification & Tracing** | `pytest` + `Playwright` + `Langfuse`/`LangSmith` (optional) | 4-layer gate, failure taxonomy, trace export |

---

## 3. High-Level Specs (`SPEC-001` → `SPEC-006`)

| Spec | Scope | Primary Lifecycle Stages | Model / Effort |
|---|---|---|---|
| **SPEC-001** | **Local Voice (`XTTS-v2`), `faster-whisper` & `Remotion`/`FFmpeg` Render Spike** | `Understand`, `Plan`, `Build`, `Test` | `high` (VRAM `<4 GB`, chunking, QA checks) |
| **SPEC-002** | **Storyboards, *Hooked* Rubric & Mandatory Human-Gate State Machine** | `Plan`, `Build`, `Test` | `high` (invariants, revision invalidation, idempotency) |
| **SPEC-003** | **4-Channel Packager (`YT Shorts / IG Reels / Threads / X`) & Bundle Exporter** | `Build`, `Test`, `Review` | `medium` (templates, formatting constraints, ZIP manifest) |
| **SPEC-004** | **Analytics CSV/JSON Ingest & Retention-to-Hook Feedback Loop** | `Build`, `Test`, `Review` | `medium` / `high` (CSV parsing, hook-retention correlation) |
| **SPEC-005** | **React Bento Studio UI & Key-Free Live Demo Mode + Playwright E2E** | `Build`, `Test`, `Review`, `Document` | `low`/`medium` (components); `high` (state + E2E QA) |
| **SPEC-006** | **GitHub Actions CI, `@codex review` PRs, Scheduled Checks & Live Deploy** | `Ship`, `Automate`, `Document` | `medium` (CI/deploy); `high` (security & Evidence Pack) |

---

## 4. Design System & UI/UX Direction (From `[local path]` Studio v8 + `impeccable` + `BoardUI`)
Port clean visual craft without copying any personal data from `[local path]`:
- **Shell & Grid:** Open top breathing space + **left `58px` 1.5px-stroke SVG micro-rail** (`Studio`, `Queue/Specs`, `4-Channel Packs`, `Analytics`, `Evidence`) + **12-column Bento grid** (`18px` outer / `10px` inner concentric radius).
- **Hierarchy & Anti-Bloat:** 4-tier theme-adaptive text luminance (`--text-1..4`), strict 3-data-point resting rows (`[Status]` + `[Title]` + `[Action]`), and progressive disclosure (long specs/transcripts behind expandable panels or `ⓘ` popovers).
- **UI/UX Verification:** Playwright tests at `1440px`, `768px`, and `390px` verifying keyboard navigation (`J/K`), zero horizontal overflow, zero `pageerror`, and zero HTTP `>=400`.
- **90-Second Key-Free Judge Flow:** Load Live URL → pick a sample topic/analytics fixture → critique & select 1 *Hooked* angle → edit storyboard beat → preview pre-rendered `Remotion` + voice Short → inspect 4-channel export + analytics hook score.
