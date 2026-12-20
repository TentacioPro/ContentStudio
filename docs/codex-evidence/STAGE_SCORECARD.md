# 8-Stage Codex Lifecycle Scorecard

## December 19–20 release checkpoint

| Stage | Verified or pending evidence |
|---|---|
| Understand, Plan | HQ traced the earlier concept and narrowed the judge path to the authored fixture, two editorial gates, and a matching preview. The coordinator assigned bounded research and review briefs. [HQ release coordination](sessions/2026-12-19-hq-release-coordination.md) · [Repository structure review](sessions/2026-12-19-hq-repo-structure.md) |
| Build, Test | Antigravity supplied the `uv` lockfile and the judge walkthrough in separate worktrees. Codex HQ independently replayed both editorial gates and verified the approval-bound FFmpeg clip from an empty database. The latest locked checkout passed 36 focused tests and 203 overall, and a clean-ZIP extraction retest on December 20 passed all 203 tests with matching checksums. [Worker 1 environment](sessions/2026-12-19-worker-1-uv-http.md) · [Worker 2 walkthrough](sessions/2026-12-19-worker-2-judge-walkthrough.md) |
| Review, Document | HQ compared the independent Gemini handback with the organizer and Astral sources. Antigravity independently identified the missing test dependency and the existing renderer's approved-task prerequisite. HQ reviewed the new runner, checked refusal behavior, and visually inspected the opening, payoff, and closing captions. The fresh Goldfish reviewer followed the README from a clean checkout and verified the approval-bound preview in 31.438 s after setup, including both confirmations. [Worker 3 Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md) · [Dec 19–20 release & evidence refresh](sessions/2026-12-20-release-evidence-refresh.md) |
| Ship, Automate | Public repository `TentacioPro/ContentStudio` and Release `v0.1.0` (`370084b`) published with verified signed-out SHA-256 checksums on `ContentStudio-v0.1.0.zip` and `demo.mp4`; GitHub Actions CI (`ubuntu-24.04` run `50610183910`) passed green (`203` pytest + `scripts.check_evidence`); post-v0.1.0 Antigravity Studio & Media R&D documented cleanly in [Antigravity R&D digest](sessions/2026-12-20-antigravity-studio-and-media-lab-rd.md). [Worker 4 release handback](sessions/2026-12-19-worker-4-public-release.md) |

The [HQ session digest](sessions/2026-12-19-hq-release-coordination.md) and [December 19–20 refresh digest](sessions/2026-12-20-release-evidence-refresh.md) record the evidence, model and effort provenance, and multi-tool attribution for this checkpoint.

## Lifecycle evidence

| Stage | Status | Primary Evidence / Files | Capabilities & Surfaces | Model & Effort Used |
|---|---|---|---|---|
| **1. Understand** | `done` | [SPEC-001 hardware decision](SPEC-001-spike.md), [CONTEXT.md](../../CONTEXT.md), [Repo structure review](sessions/2026-12-19-hq-repo-structure.md) | Scoped hardware feasibility evidence, local GPU benchmark, primary-source contest & tooling checks | Codex `gpt-6.2-sol` (`xhigh` / `high`); Gemini Neon (`unknown`) |
| **2. Plan** | `done` | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md), [approved SPEC-002](../../specs/SPEC-002-storyboard-and-hook-gates.md), [owner approval](sessions/2026-12-04-SPEC-002-plan-revision-coordinator.md) | Codex Desktop, repository skills, canonical SHA-256 spec hash, owner approval | Codex `gpt-6.2-sol` (`xhigh` / `high`) |
| **3. Build** | `done` | `contentstudio/`, [spec001_voice.py](../../scripts/spec001_voice.py), [spec001_render.py](../../scripts/spec001_render.py), [spec002_walkthrough.py](../../scripts/spec002_walkthrough.py), [Worker 1](sessions/2026-12-19-worker-1-uv-http.md), [Worker 2](sessions/2026-12-19-worker-2-judge-walkthrough.md) | Isolated worktrees, test-first Codex workers, bounded Antigravity lockfile & walkthrough handbacks verified by Codex HQ | Codex `gpt-6.2-sol` (`high` / `medium`); Antigravity (`medium`) |
| **4. Test** | `done` | [SPEC-001 spike](SPEC-001-spike.md), [Worker 2 verification](sessions/2026-12-19-worker-2-judge-walkthrough.md), [Worker 4 verification](sessions/2026-12-19-worker-4-public-release.md). 203 tests passed in a fresh locked Windows environment and from a clean ZIP extraction. | Targeted red/green unit tests, real loopback HTTP, FFmpeg/FFprobe full decode, clean ZIP smoke | Codex `gpt-6.2-sol` (`high`); Antigravity (`medium`); Claude (`unknown`) |
| **5. Review** | `done` | [SPEC-001 review and merge evidence](SPEC-001-spike.md), SPEC-002 final review digests below, [Worker 3 Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md) | Fresh-context Standards and Spec reviews, mutation tests, and a clean-checkout Goldfish README replay (`31.438 s`) | Codex `gpt-6.2-sol` (`high` / `medium`); Antigravity read-only audit (`unknown`) |
| **6. Document** | `done` | [README.md](../../README.md), [ARCHITECTURE_AND_SPECS.md](../ARCHITECTURE_AND_SPECS.md), [Spike report](SPEC-001-spike.md), [Timeline (34 sessions)](TIMELINE.md), [Prompt log](PROMPTS.md), [61 session digests](sessions/), [Antigravity R&D digest](sessions/2026-12-20-antigravity-studio-and-media-lab-rd.md) | Sanitized 34-session telemetry (`332` active min, `1,178` tool calls), commit map, prompt log, multi-tool attribution, and full Antigravity Studio/Media R&D digest | Codex `gpt-6.2-sol` (`high` / `medium` / `low`); Claude (`unknown`); Antigravity (`high`) |
| **7. Ship** | `done` | [Release notes](../RELEASE_NOTES.md), [LICENSE](../../LICENSE), [Worker 4 verification](sessions/2026-12-19-worker-4-public-release.md), [Dec 19–20 refresh](sessions/2026-12-20-release-evidence-refresh.md) | Public GitHub repo `TentacioPro/ContentStudio` and Release `v0.1.0` live with signed-out verified `ContentStudio-v0.1.0.zip`, `demo.mp4`, and `SHA256SUMS.txt` | Codex `gpt-6.2-sol` (`high`); Claude (`unknown`); Antigravity (`high`) |
| **8. Automate** | `done` | [CI workflow](../../.github/workflows/ci.yml), [evidence check](../../scripts/check_evidence.py), [release packaging script](../../scripts/package_release.ps1) | Locked `uv` CI + daily schedule verified green on GitHub Actions (`ubuntu-24.04` run `50610183910`: 203 tests + evidence verifier) | Codex `gpt-6.2-sol` (`high` / `medium`); Antigravity (`high`) |

## Timeline and CI verification

- **Timeline (3–4 December automated export):** [TIMELINE.json](TIMELINE.json) and [TIMELINE.md](TIMELINE.md) record all `34` matched Codex rollout sessions (`332` active minutes, `1,178` tool calls, `gpt-6.2-sol` across `xhigh`/`high`/`medium`/`low` reasoning efforts) with anonymized `session-<12hex>` identifiers and `54` publication commits through `370084b1`. December 19–20 work is captured in the sanitized session digests without automated token counts.
- **CI and evidence checks:** `.github/workflows/ci.yml` runs `uv sync --locked --python 3.11`, FFmpeg, full `pytest` on push/PR, and a daily scheduled check of `tests/test_spec002_walkthrough.py`, loopback HTTP approval gates, encoded media hashes, and `python -m scripts.check_evidence`. Verified green on GitHub Actions (`ubuntu-24.04`, run `50610183910`, `203` tests + evidence verifier).

## SPEC-002 completion

| Integrated change | Original Merge (mapped in [PUBLIC_COMMIT_MAP.tsv](PUBLIC_COMMIT_MAP.tsv)) | Full suite on main | Final Standards | Final Spec |
|---|---|---:|---|---|
| Storyboard compiler | `5381367` (`f1d4f63`) | 144 passed | [PASS](sessions/2026-12-04-SPEC-002-compiler-final-standards-reviewer.md) | [PASS](sessions/2026-12-04-SPEC-002-compiler-final-spec-reviewer.md) |
| Editorial gates and approval receipt service | `92667d4` (`f26339e`) | 161 passed | [PASS](sessions/2026-12-04-SPEC-002-service-final-review.md) | [PASS](sessions/2026-12-04-SPEC-002-service-final-review.md) |
| Approval-bound preview | `db1ad81` (`6c539df`) | 172 passed | [PASS](sessions/2026-12-04-SPEC-002-preview-final-review.md) | [PASS](sessions/2026-12-04-SPEC-002-preview-final-review.md) |
| Public evidence exporter | `9339535` (`0cfcf8d`) | 195 passed | [PASS](sessions/2026-12-04-SPEC-002-evidence-first-review.md) | [PASS](sessions/2026-12-04-SPEC-002-evidence-first-review.md) |

The cleared captions-only demo came from revision 4, approved through real loopback HTTP. The rendered clip has 86 timed words over 36 seconds, a 1080 × 1920 H.264 video stream with AAC audio, −16.01 LUFS integrated loudness, and −6.9 dBTP true peak. The SHA-256 is `8c89906c56f5d3d41ca0695743e378dc00f3518618132540c93f18be65bc902f`. Verification included a full decode and visual inspection of the opening, payoff, and close. Generated media stayed local. [Preview integration evidence](sessions/2026-12-04-SPEC-002-preview-main-integration.md)

### Nonblocking hardening follow-ups

- Check the local storage privacy boundary with custom Git ignore overrides. [Service review](sessions/2026-12-04-SPEC-002-service-final-review.md)
- Publish the MP4 and sidecar atomically and establish trusted asset provenance before a later export consumes them. [Preview review](sessions/2026-12-04-SPEC-002-preview-final-review.md)
- Handle deeply nested malformed rollout JSON without aborting the evidence export. [Exporter review](sessions/2026-12-04-SPEC-002-evidence-first-review.md)
