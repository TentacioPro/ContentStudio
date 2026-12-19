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
| Coordinator | Define the rubric, storyboard compiler, and mandatory human gates. | `gpt-6.2-sol` / `xhigh` recorded in the local rollout. `high` requested. | Initial draft · [session digest](sessions/2026-12-04-SPEC-002-plan-coordinator.md) |
| Coordinator | Revise SPEC-002 after the pre-approval architecture check. | `gpt-6.2-sol` / `xhigh` recorded in the local rollout. `high` requested. | [Approved revision](../../specs/SPEC-002-storyboard-and-hook-gates.md) · [session digest](sessions/2026-12-04-SPEC-002-plan-revision-coordinator.md) |

The revised plan was presented at `2026-12-04T09:23:47+05:30`. The owner approved it with “start” at `2026-12-04T09:40:00+05:30`. The matching user event in the local Codex rollout was recorded at `2026-12-04T09:40:00.467+05:30`. [Plan revision digest](sessions/2026-12-04-SPEC-002-plan-revision-coordinator.md)

## SPEC-002 · Build, test, review, and documentation (4 December 2026)

Model and effort come from each run's local Codex rollout where verified.

| Run (IST) | Role | Prompt summary | Model and effort | Result |
|---|---|---|---|---|
| 09:41:03 | Worker | Build the deterministic compiler and authored demo fixture test-first. | `gpt-6.2-sol` / `high` | `e12123d` · [digest](sessions/2026-12-04-SPEC-002-compiler-worker.md) |
| 09:43:41 | Worker | Build durable editorial gates, approval receipts, and loopback routes. | `gpt-6.2-sol` / `high` | `f5fba8f` · [digest](sessions/2026-12-04-SPEC-002-service-worker.md) |
| 09:50:02 | Reviewer | Verify compiler behavior against the approved spec. | `gpt-6.2-sol` / `high` | PASS · `e12123d` · [digest](sessions/2026-12-04-SPEC-002-compiler-first-spec-reviewer.md) |
| 09:50:12 | Reviewer | Check compiler bounds and the fixture against repository standards. | `gpt-6.2-sol` / `high` | FAIL · `e12123d` · [digest](sessions/2026-12-04-SPEC-002-compiler-first-standards-reviewer.md) |
| 09:51:58 | Worker | Tighten compiler bounds and add regression cases. | `gpt-6.2-sol` / `high` | `e711326` · [digest](sessions/2026-12-04-SPEC-002-compiler-fix1-worker.md) |
| 09:54:30 | Reviewer | Recheck compiler behavior after the bounds fix. | `gpt-6.2-sol` / `high` | PASS · `e711326` · [digest](sessions/2026-12-04-SPEC-002-compiler-final-spec-reviewer.md) |
| 09:54:39 | Reviewer | Recheck compiler standards and the full suite. | `gpt-6.2-sol` / `high` | PASS · `e711326` · [digest](sessions/2026-12-04-SPEC-002-compiler-final-standards-reviewer.md) |
| 09:56:50 | Coordinator | Verify the compiler merge on main. | `gpt-6.2-sol` / `xhigh` | `5381367` · [digest](sessions/2026-12-04-SPEC-002-compiler-integration-coordinator.md) |
| 09:57:50 | Worker | Build the approval-bound preview and run provisional media checks. | `gpt-6.2-sol` / `high` | Interrupted · [digest](sessions/2026-12-04-SPEC-002-preview-interrupted-worker.md) |
| 09:58:50 | Reviewer | Exercise the gate and approval contract over HTTP and after restart. | `gpt-6.2-sol` / `high` | FAIL · `f5fba8f` · [digest](sessions/2026-12-04-SPEC-002-service-first-spec-reviewer.md) |
| 09:58:59 | Reviewer | Review the original service implementation against repository standards. | `gpt-6.2-sol` / `high` | FAIL · `f5fba8f` · [digest](sessions/2026-12-04-SPEC-002-service-first-standards-reviewer.md) |
| 10:01:32 | Worker | Fix the state and approval regressions from the first review. | `gpt-6.2-sol` / `high` | `b3f10f4` · [digest](sessions/2026-12-04-SPEC-002-service-fix1-worker.md) |
| 10:07:10 | Reviewer | Recheck approval semantics with two independent tasks. | `gpt-6.2-sol` / `high` | PASS · `b3f10f4` · [digest](sessions/2026-12-04-SPEC-002-service-round1-spec-reviewer.md) |
| 10:07:19 | Reviewer | Recheck service standards and reproduce the Windows path alias issue. | `gpt-6.2-sol` / `high` | FAIL · `b3f10f4` · [digest](sessions/2026-12-04-SPEC-002-service-round1-standards-reviewer.md) |
| 10:09:22 | Worker | Reproduce Windows path alias cases and preserve the fix. | `gpt-6.2-sol` / `high` | Interrupted · [digest](sessions/2026-12-04-SPEC-002-service-fix2-interrupted-worker.md) |
| 13:14:10 | Coordinator | Recover and rerun the Windows path alias fix. | `gpt-6.2-sol` / `xhigh` | `2af40cb` · [digest](sessions/2026-12-04-SPEC-002-service-fix2-recovery.md) |
| 13:17:33 | Reviewer | Verify both review axes for the service and its privacy boundary. | `gpt-6.2-sol` / `high` | PASS · `2af40cb` · [digest](sessions/2026-12-04-SPEC-002-service-final-review.md) |
| 13:18:30 | Coordinator | Verify the service merge on main. | `gpt-6.2-sol` / `xhigh` | `92667d4` · [digest](sessions/2026-12-04-SPEC-002-service-main-integration.md) |
| 13:19:33 | Coordinator | Recover the preview patch and retest against the merged service. | `gpt-6.2-sol` / `xhigh` | `77fa565` · [digest](sessions/2026-12-04-SPEC-002-preview-recovery.md) |
| 13:22:20 | Reviewer | Verify preview binding and decoded media. Reproduce sidecar binding failures. | `gpt-6.2-sol` / `high` | FAIL · `77fa565` · [digest](sessions/2026-12-04-SPEC-002-preview-first-review.md) |
| 13:25:22 | Worker | Add provenance regressions and fix the preview binding. | `gpt-6.2-sol` / `medium` | `3f11632` · [digest](sessions/2026-12-04-SPEC-002-preview-fix1-worker.md) |
| 13:28:24 | Reviewer | Verify both review axes and decode three checkpoints in a fresh render. | `gpt-6.2-sol` / `high` | PASS · `3f11632` · [digest](sessions/2026-12-04-SPEC-002-preview-final-review.md) |
| 13:29:52 | Coordinator | Verify the preview merge and render from the approved loopback revision. | `gpt-6.2-sol` / `xhigh` | `db1ad81` · [digest](sessions/2026-12-04-SPEC-002-preview-main-integration.md) |
| 13:42:09 | Worker | Build regression-tested rollout attribution and public field sanitization. | `gpt-6.2-sol` / `medium` | `8898eca` · [digest](sessions/2026-12-04-SPEC-002-evidence-worker.md) |
| 13:46:21 | Reviewer | Independently verify both review axes for the exporter. | `gpt-6.2-sol` / `high` | PASS · `8898eca` · [digest](sessions/2026-12-04-SPEC-002-evidence-first-review.md) |
| 13:47:45 | Coordinator | Verify the evidence exporter merge on main. | `gpt-6.2-sol` / `xhigh` | `9339535` · [digest](sessions/2026-12-04-SPEC-002-evidence-main-integration.md) |
| 13:47:47 | Coordinator | Backfill interrupted runs from local rollout metadata and verify owner approval. | `gpt-6.2-sol` / `xhigh` | `abc6c0d` · [digest](sessions/2026-12-04-SPEC-002-evidence-rollout-backfill.md) |
| 13:48:43 | Worker | Sync the completion docs and regenerate the public timeline. | `gpt-6.2-sol` / `low` | [digest](sessions/2026-12-04-SPEC-002-doc-sync-worker.md) |
| 13:54:27 | Coordinator | Verify final main tests, approval source, media checksum and the evidence index. | `gpt-6.2-sol` / `xhigh` | `4aa267c` · [digest](sessions/2026-12-04-SPEC-002-doc-main-integration.md) |

## December 19 · HQ release coordination

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| HQ · Codex Desktop | Recover the evidence behind the product, define a self-contained uv release, verify the clean-checkout media path, and organize separate worker briefs with an independent judge check. | `gpt-6.2-sol` / `high`, verified from the HQ chat metadata | Report and release brief at `3414828`. [HQ digest](sessions/2026-12-19-hq-release-coordination.md) |
| Research worker · Gemini Tasks | Verify the month-long contest requirements from organizer pages and propose a fresh Windows smoke checklist using the official uv docs. Public sources only. | Gemini Neon, as displayed in the app. Effort unavailable. | Completed. HQ verified the submission format and used explicit lockfile enforcement. [HQ digest](sessions/2026-12-19-hq-release-coordination.md) |
| Release auditor · Antigravity | Inspect the five owner-approved files in an isolated snapshot. Identify the first locked acceptance check and the current prerequisite for a render from an empty database. Read-only scope. | Model and effort unavailable in the returned trace. | FIX. HQ reproduced the empty-database failure from a clean export. [HQ digest](sessions/2026-12-19-hq-release-coordination.md) |

## December 19 · Repository structure review

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| HQ · Codex Desktop | Compare the official Design Agent repository and Claude Code article with the local modules. Shorten the root instructions and document which practices fit the current release. | `gpt-6.2-sol` / `high`, HQ chat metadata | [Structure digest](sessions/2026-12-19-hq-repo-structure.md) |
| Research worker · Gemini Tasks | Find public-source patterns for a small local repo. Compare workflow docs, handoffs, and render verification with alternatives. | Gemini Neon, as displayed in the app. Effort unavailable. | Completed. HQ verified the upstream references and retained the existing approval state and renderer. [Structure digest](sessions/2026-12-19-hq-repo-structure.md) |

## December 19 · Worker 1 locked environment

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| Implementation worker · Antigravity CLI | In an isolated ContentStudio worktree, add pytest and the uv lockfile, preserve all runtime pins and existing tests, then run the HTTP module and full suite. | Claude Opus 5.5 / medium, as displayed in the CLI | [Worker 1 digest](sessions/2026-12-19-worker-1-uv-http.md) |
| HQ verifier · Codex Desktop | Compare the metadata and lockfile with baseline, then sync and run the same checks from a fresh export and cache. | `gpt-6.2-sol` / `high`, HQ chat metadata | 17 targeted and 195 full tests passed. [Worker 1 digest](sessions/2026-12-19-worker-1-uv-http.md) |

## December 19 · Worker 2 judge walkthrough

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| Nested implementation worker · Antigravity CLI | Package the authored SPEC-002 fixture as a two-confirmation CLI. Start from an empty database over real loopback HTTP and publish only the FFmpeg media that binds to the official approval receipt. | Gemini Neon / medium, as displayed in the CLI | Two-file walkthrough and test handback. The worker’s uv command stopped at the Windows cache lock. [Worker 2 digest](sessions/2026-12-19-worker-2-judge-walkthrough.md) |
| HQ verifier · Codex Desktop | Review the two-file diff, replay both gates in a clean checkout, independently decode the output, exercise refusals, and run the complete suite. | `gpt-6.2-sol` / `high`, HQ chat metadata | Revision 4 preview verified. 36 focused and 203 full tests passed. [Worker 2 digest](sessions/2026-12-19-worker-2-judge-walkthrough.md) |

## December 19 · Worker 3 Goldfish review

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| Fresh-context reviewer · Codex subagent | Use only the README, clean release candidate, and evidence index. Follow the judge instructions, time the first approved preview, verify the clip and its binding, and return PASS or FIX. | Inherited the HQ session model and effort (`gpt-6.2-sol` / `high`) | PASS on `c117685`. 3.620 s setup and 31.438 s through the first approved preview. [Worker 3 handback](sessions/2026-12-19-worker-3-goldfish.md) |
| HQ coordinator · Codex Desktop | Prepare the pristine release candidate, verify the worker's published outputs, and record the verdict without editing the reviewed candidate. | `gpt-6.2-sol` / `high`, HQ chat metadata | Confirmed candidate identity and media metadata, checked MP4 hash against the asset sidecar, and recorded the handback. [Worker 3 handback](sessions/2026-12-19-worker-3-goldfish.md) |

## December 19 · Worker 4 public release preparation

| Role and surface | Prompt summary | Model and effort | Handback |
|---|---|---|---|
| Release worker · Codex subagent | Prepare the judge-first README, GitHub release notes, and committed-revision packaging command in an isolated branch. Exercise the ZIP and keep the release local for owner review. | Inherited `gpt-6.2-sol` / `high` | Rebuilt the runnable ZIP, verified the preview binding, and passed 17 focused and 203 full tests. [Worker 4 handback](sessions/2026-12-19-worker-4-public-release.md) |
| HQ · Codex Desktop | Review the handback, audit the publication history, verify the package and media independently, and record evidence for the owner's publication decision. | `gpt-6.2-sol` / `high`, HQ chat metadata | Verified the sanitized publication copy and local release artifacts. [Worker 4 handback](sessions/2026-12-19-worker-4-public-release.md) |
