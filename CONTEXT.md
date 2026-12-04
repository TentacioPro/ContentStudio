# CONTEXT — ContentStudio (`Build with Codex`)

Updated: `2026-12-04` · Repo: `[local path]` · Contest Portal: `https://www.geeksforgeeks.org/build-with-codex-access-code`

## 1. Challenge & Submission Contract
- **Event:** GeeksforGeeks × OpenAI **Build with Codex: One-Month Challenge** (`2026-11-21` → `2026-12-21`, solo).
- **Prize Pool:** `₹6,00,000` (`1st: ₹3,00,000` · `2nd: ₹2,00,000` · `3rd: ₹1,00,000`) + OpenAI & GfG scorecard and certificate.
- **Required Deliverables (Google Form):**
  1. **Public GitHub repository** with source code, commit history, **`AGENTS.md`**, and tests (no confidential employer code, customer data, or credentials).
  2. **Codex Evidence Pack Link** documenting all **8 official lifecycle stages** (`Understand`, `Plan`, `Build`, `Test`, `Review`, `Document`, `Ship`, `Automate`), capabilities, and models used → [`docs/codex-evidence/README.md`](docs/codex-evidence/README.md).
  3. **Live Project URL or Runnable Release** with clear setup instructions.
  - *Welcome additions noted on form:* PRs with `@codex review`, scheduled tasks, skills, and GitHub Actions.
- **Official 100-Point Rubric:**
  - Lifecycle Coverage & Depth (**30**) · Codex Capability Use & Fit (**25**) · Model & Reasoning-Effort Discipline (**20**) · Working Result & Engineering Craft (**15**) · Problem Worth Solving & Originality (**10**).

## 2. What `ContentStudio` Is (Locked Scope)
A **local-first AI Content Creator & Management Studio** for short-form English video & 4-channel repurposing, paired with a **key-free hosted Live Demo** for judges:
1. **Skill-Guided Ideation & *Hooked* Retention Gate:** Niche/trend discovery + *Hooked* behavioral loop (`Trigger → Action → Variable Reward → Investment`) + mandatory human hook selection (anti-AI-slop).
2. **Script & Storyboard Compiler:** Tight 30–45s English script + beat JSON (`text`, `visual_cue`, `sfx_tag`, `duration_hint`) with deterministic word/hook validation.
3. **Local Voice Clone + SFX + `Remotion` Render Engine (`RTX 3050 4 GB`):**
   - **Voice (`XTTS-v2` FP16/INT8, English-only):** Zero-shot cloning from 1–3 clean local WAV clips (`~1.3–3.5 GB` VRAM, chunked `<=20` words).
   - **Captions (`faster-whisper`):** Word-level timestamps for animated captions.
   - **Render & Audio (`Remotion` + `FFmpeg`):** One crisp `1080×1920` vertical template + curated SFX mix (`-16 LUFS`) + deterministic Video QA validator.
4. **4-Channel Packager & Real Analytics Feedback Loop:** Exports copy-ready bundles for **YouTube Shorts, Instagram Reels, Threads, and X**, and ingests **real YouTube Studio / IG Insights CSV/JSON exports** into SQLite (`viewed vs. swiped away`, `avg % viewed`, `3s retention`) to feed winning hooks back into Stage 1.
5. **Key-Free Live Demo Mode:** Deployed Live URL lets any judge run the ideation → *Hooked* critique → storyboard → 4-channel pack → analytics optimization loop with pre-rendered sample shorts (no GPU or paid API keys required).

- **Blog export** adds a fifth pack alongside YouTube Shorts, Instagram Reels, Threads, and X. The owner approved the BlogKit reuse on 3 December 2026. Include it in SPEC-003.

## 3. Explicit Cuts (Post-Dec 21 — Do NOT Build in MVP)
- Live 4-platform auto-posting OAuth (`YouTube / Meta / Threads / X` app approvals take weeks).
- Cloud GPU hosting for `XTTS-v2` / live `Remotion` renders (keep heavy media generation local; keep Live URL fast & deterministic).
- Generative audio-FX AI models (use `FFmpeg` + curated SFX library).
- Tamil/Tanglish TTS voice cloning (handled separately from this English-first MVP; Wispr Flow hackathon `[local path]` covers Tanglish voice workflows).

## 4. Calendar & Immediate Next Action
- **Priority Window `Nov 26–29`:** Complete **Scaler × Wispr Flow (`[local path]`)** R1/R2 first.
- **Next Step Here (`SPEC-002`)** — Review and approve the [storyboard compiler and human hook gate](specs/SPEC-002-storyboard-and-hook-gates.md). After approval, build the deterministic rubric and compiler, followed by the two-gate task service. The key-free demo uses the verified SPEC-001 captions-only path. [SPEC-001 evidence](docs/codex-evidence/SPEC-001-spike.md)

## 5. Deep Context Docs
- [docs/CONTEST_RUBRIC_AND_WORKFLOW.md](docs/CONTEST_RUBRIC_AND_WORKFLOW.md) — Official scoring rubric, 12 `agent-engine` sprint rules, 4-layer gate, and Codex Evidence workflow.
- [docs/ARCHITECTURE_AND_SPECS.md](docs/ARCHITECTURE_AND_SPECS.md) — Core pipeline, OSS offloading stack, `SPEC-001`..`SPEC-006`, and UI/UX design tokens.
- [docs/DESIGN_IDEAS_AND_HOOKED_FRAMEWORK.md](docs/DESIGN_IDEAS_AND_HOOKED_FRAMEWORK.md) — Anti-slop human gates, *Hooked* behavioral patterns, LangChain Content Studio memory separation, and 4-channel repurposing rules.
