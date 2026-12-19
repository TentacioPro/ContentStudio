# 8-Stage Codex Lifecycle Scorecard

## December 19 release checkpoint

| Stage | Verified or pending evidence |
|---|---|
| Understand, Plan | HQ traced the earlier concept and narrowed the judge path to the authored fixture, two editorial gates, and a matching preview. The coordinator assigned bounded research and review briefs. |
| Build, Test | Antigravity supplied the uv lockfile and the judge walkthrough in separate worktrees. Codex HQ independently replayed both editorial gates and verified the approval-bound FFmpeg clip from an empty database. The latest locked checkout passed 36 focused tests and 203 overall. [Worker 1 environment](sessions/2026-12-19-worker-1-uv-http.md) · [Worker 2 walkthrough](sessions/2026-12-19-worker-2-judge-walkthrough.md) |
| Review, Document | HQ compared the independent Gemini handback with the organizer and Astral sources. Antigravity independently identified the missing test dependency and the existing renderer's approved-task prerequisite. HQ reviewed the new runner, checked refusal behavior, and visually inspected the opening, payoff, and closing captions. The fresh Goldfish reviewer followed the README from a clean checkout and verified the approval-bound preview in 31.438 s after setup, including both confirmations. [Worker 3 Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md) |
| Ship, Automate | HQ prepared the public history and verified the runnable v0.1.0 ZIP. A local script packages an explicit Git revision. Public release, submission, hosted CI, and scheduled verification remain pending. [Worker 4 release handback](sessions/2026-12-19-worker-4-public-release.md) |

The [HQ session digest](sessions/2026-12-19-hq-release-coordination.md) records the evidence, model and effort provenance, and decisions for this checkpoint.

## Lifecycle evidence

| Stage | Status | Primary Evidence / Files | Codex Capabilities & Surfaces | Model & Effort Used |
|---|---|---|---|---|
| **1. Understand** | `in_progress` | [SPEC-001 hardware decision](SPEC-001-spike.md) and `CONTEXT.md` | Scoped hardware feasibility evidence, local GPU benchmark | `high` on the hardware worker |
| **2. Plan** | `in_progress` | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md), [approved SPEC-002](../../specs/SPEC-002-storyboard-and-hook-gates.md), [owner approval](sessions/2026-12-04-SPEC-002-plan-revision-coordinator.md) | Codex Desktop, repository skills, canonical SHA-256, owner approval | High requested for SPEC-001 and SPEC-002 planning |
| **3. Build** | `in_progress` | `scripts/spec001_voice.py`, `scripts/spec001_render.py`, `remotion/spec001/` | Two isolated worktrees on D:, native Codex Desktop workers, test-first work | `high` for audio and render invariants |
| **4. Test** | `in_progress` | [SPEC-001 spike](SPEC-001-spike.md) and [Worker 2 verification](sessions/2026-12-19-worker-2-judge-walkthrough.md). 203 tests passed in a fresh locked Windows environment. | Targeted red/green tests, loopback HTTP, encoded media checks, and an independent locked-environment run | `medium` for the Antigravity handback and `high` for Codex HQ verification |
| **5. Review** | `in_progress` | [SPEC-001 review and merge evidence](SPEC-001-spike.md) and [Worker 3 Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md) | Fresh spec and standards reviews, mutation tests, and a fresh-context README replay from a clean release checkout | `high` |
| **6. Document** | `in_progress` | [Spike report](SPEC-001-spike.md), [session digests](sessions/), [prompt log](PROMPTS.md) | Evidence exporter and sanitized run digests | Worker and review effort recorded per digest |
| **7. Ship** | `in_progress` | [Release notes](../RELEASE_NOTES.md) and [Worker 4 verification](sessions/2026-12-19-worker-4-public-release.md) | Fresh ZIP extraction and key-free walkthrough. Public release pending. | `high` |
| **8. Automate** | `in_progress` | [Release packaging script](../../scripts/package_release.ps1) | Committed-tree ZIP and overwrite protection. Hosted CI and scheduled checks pending. | `high` |


## SPEC-002 completion

| Integrated change | Merge | Full suite on main | Final Standards | Final Spec |
|---|---|---:|---|---|
| Storyboard compiler | `5381367` | 144 passed | [PASS](sessions/2026-12-04-SPEC-002-compiler-final-standards-reviewer.md) | [PASS](sessions/2026-12-04-SPEC-002-compiler-final-spec-reviewer.md) |
| Editorial gates and approval receipt service | `92667d4` | 161 passed | [PASS](sessions/2026-12-04-SPEC-002-service-final-review.md) | [PASS](sessions/2026-12-04-SPEC-002-service-final-review.md) |
| Approval-bound preview | `db1ad81` | 172 passed | [PASS](sessions/2026-12-04-SPEC-002-preview-final-review.md) | [PASS](sessions/2026-12-04-SPEC-002-preview-final-review.md) |
| Public evidence exporter | `9339535` | 195 passed | [PASS](sessions/2026-12-04-SPEC-002-evidence-first-review.md) | [PASS](sessions/2026-12-04-SPEC-002-evidence-first-review.md) |

The cleared captions-only demo came from revision 4, approved through real loopback HTTP. The rendered clip has 86 timed words over 36 seconds, a 1080 × 1920 H.264 video stream with AAC audio, −16.01 LUFS integrated loudness, and −6.9 dBTP true peak. The SHA-256 is `8c89906c56f5d3d41ca0695743e378dc00f3518618132540c93f18be65bc902f`. Verification included a full decode and visual inspection of the opening, payoff, and close. Generated media stayed local. [Preview integration evidence](sessions/2026-12-04-SPEC-002-preview-main-integration.md)

### Nonblocking hardening follow-ups

- Check the local storage privacy boundary with custom Git ignore overrides. [Service review](sessions/2026-12-04-SPEC-002-service-final-review.md)
- Publish the MP4 and sidecar atomically and establish trusted asset provenance before a later export consumes them. [Preview review](sessions/2026-12-04-SPEC-002-preview-final-review.md)
- Handle deeply nested malformed rollout JSON without aborting the evidence export. [Exporter review](sessions/2026-12-04-SPEC-002-evidence-first-review.md)
