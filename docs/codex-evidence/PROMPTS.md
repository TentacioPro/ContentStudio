# Codex Prompts & Goal Log (`PROMPTS.md`)

Tracks every goal prompt, spec prompt, and review prompt across `ContentStudio`, paired with the model, reasoning effort, and resulting commit/spec.

---

## Stage 1 — Understand & Bootstrap (`2026-11-26`)

- **Goal Prompt (Locked `2026-11-26`):**
  > Build a local-first Content Creator & Management Studio for English short-form content (`XTTS-v2` local voice clone + `Remotion` + `FFmpeg` + *Hooked* retention triggers + 4-channel export packs for YT Shorts / IG Reels / Threads / X + real CSV/JSON analytics feedback), paired with a key-free hosted Live Demo and complete 8-stage Codex Evidence Pack.
- **Model & Effort Rationale:** `high` reasoning for scope cut (deferring 4-platform live OAuth and cloud GPU hosting while preserving real local voice cloning + real CSV analytics + deterministic Live Demo).
- **Evidence Setup:** `AGENTS.md`, `docs/codex-evidence/*`, `scripts/codex_evidence.py`, `tests/test_codex_evidence.py`.

## Stage 2 · SPEC-001 planning (2026-12-03)

| Role | Prompt | Model and effort | Result |
|---|---|---|---|
| Coordinator | Define the next unfinished spec from the orchestrator brief and the harness plan, then stop at the scope gate. | GPT-6 via Codex Desktop. High requested for the hardware and fit decision, effective setting unverified. | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md) · [session digest](sessions/2026-12-03-SPEC-001-plan-coordinator.md) |

## SPEC-001 · Build, test, review, and integration (3–4 December 2026)

| Run (IST) | Role | Prompt summary | Model and effort | Result |
|---|---|---|---|---|
| 2026-12-03 21:06:32 | Worker | Asked the worker to test and build the local XTTS-v2 and faster-whisper spike. | Codex CLI. unverified. Effort high. | Launch blocked · [digest](sessions/2026-12-03-SPEC-001-voice-cli-worker.md) |
| 2026-12-03 21:06:32 | Worker | Asked the worker to test and build the vertical render, audio measurements, and fallback. | Codex CLI. unverified. Effort high. | Launch blocked · [digest](sessions/2026-12-03-SPEC-001-render-cli-worker.md) |
| 2026-12-03 21:15:47 | Worker | Implemented the FFmpeg fallback and Remotion renderer and exercised both with a fixed original fixture. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | f74dcfa · [digest](sessions/2026-12-03-SPEC-001-render-worker.md) |
| 2026-12-03 21:19 | Reviewer | Removing the gold highlight or suppressing the published timing file left the fallback tests green. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | FAIL · [digest](sessions/2026-12-03-SPEC-001-render-standards-reviewer.md) |
| 2026-12-03 21:19 | Reviewer | The fixture, highlighted captions, and 880 Hz cue passed. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | FAIL · [digest](sessions/2026-12-03-SPEC-001-render-spec-reviewer.md) |
| 2026-12-03 21:24:04 | Worker | Shared one frame schedule and tested encoded highlight pixels and the published timing file. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | f27ecb7 · [digest](sessions/2026-12-03-SPEC-001-render-fix1-worker.md) |
| 2026-12-03 21:26 | Reviewer | The isolated 20 ms caption appeared on the intended frame. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-03-SPEC-001-render-spec-r2-reviewer.md) |
| 2026-12-03 21:28 | Reviewer | Verified mutations removing gold highlights and sidecar publication now fail tests. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | FAIL · [digest](sessions/2026-12-03-SPEC-001-render-standards-r2-reviewer.md) |
| 2026-12-03 21:29:19 | Worker | Implemented separate CUDA voice and CPU caption commands. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | f825565 · [digest](sessions/2026-12-03-SPEC-001-voice-worker.md) |
| 2026-12-03 21:30:06 | Worker | Added a decoded frame test for two equal-duration words sharing a frame. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | 3235171 · [digest](sessions/2026-12-03-SPEC-001-render-fix2-worker.md) |
| 2026-12-03 21:32 | Reviewer | Standards and Spec passed. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-03-SPEC-001-render-final-reviewer.md) |
| 2026-12-03 21:32 | Reviewer | The branch was allowlisted and contained no private media. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | FAIL · [digest](sessions/2026-12-03-SPEC-001-voice-standards-reviewer.md) |
| 2026-12-03 21:33 | Reviewer | The reviewer independently verified a 32.763-second decoded voice output, four 140 ms joins, 80 ordered and matching small.en tokens, and the strict validator rejecting the measured 3,904,897,024-byte whole-device peak. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-03-SPEC-001-voice-spec-reviewer.md) |
| 2026-12-03 21:35:02 | Worker | Added command-level tests using controlled model and device dependencies. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | 0a5e352 · [digest](sessions/2026-12-03-SPEC-001-voice-fix1-worker.md) |
| 2026-12-03 21:36 | Reviewer | The shared Whisper settings preserve English, CPU int8, word timestamps, beam 5, VAD disabled, and previous-text conditioning disabled. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-03-SPEC-001-voice-spec-r2-reviewer.md) |
| 2026-12-03 21:37 | Reviewer | Both gate mutations now failed with NumPy present. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | FAIL · [digest](sessions/2026-12-03-SPEC-001-voice-standards-r2-reviewer.md) |
| 2026-12-03 21:39 | Reviewer | Started an independent Standards re-review of the NumPy gate fix. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | BLOCKED · [digest](sessions/2026-12-03-SPEC-001-voice-standards-launch-reviewer.md) |
| 2026-12-03 21:39:14 | Worker | Use a small PCM-encoding boundary to keep the CUDA CLI contract tests runnable with pytest alone. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | a25091b · [digest](sessions/2026-12-03-SPEC-001-voice-fix2-worker.md) |
| 2026-12-04 08:03 | Reviewer | Checked that the small PCM encoding extraction preserves validation, clipping, rounding and little-endian int16 output. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-04-SPEC-001-voice-spec-final-reviewer.md) |
| 2026-12-04 08:03 | Reviewer | Ran independently after the capacity reset. | Codex Desktop subagent. GPT-6 Codex Desktop, exact model label unverified. Effort high. | PASS · [digest](sessions/2026-12-04-SPEC-001-voice-standards-final-reviewer.md) |
| 2026-12-04 08:04 | Coordinator | Integrated only the independently approved revisions. | Codex Desktop. GPT-6 Codex Desktop, exact model label unverified. Effort unverified. | 5bbcb6d · [digest](sessions/2026-12-04-SPEC-001-integration-coordinator.md) |

## Stage 2 · SPEC-002 planning (2026-12-04)

| Role | Prompt | Model and effort | Result |
|---|---|---|---|
| Coordinator | Start the next unfinished spec. Define the rubric, storyboard compiler, and mandatory human gates. | Codex Desktop. Exact model and effort labels unverified. High requested for planning. | [Draft](../../specs/SPEC-002-storyboard-and-hook-gates.md) awaits owner approval. [Session digest](sessions/2026-12-04-SPEC-002-plan-coordinator.md) |
| Coordinator | Revise SPEC-002 after the pre-approval architecture check. | Codex Desktop. Exact model and effort labels unverified. High requested for planning. | [Revised draft](../../specs/SPEC-002-storyboard-and-hook-gates.md) awaits owner approval. [Session digest](sessions/2026-12-04-SPEC-002-plan-revision-coordinator.md) |
