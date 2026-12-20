# Codex Evidence Pack — ContentStudio

This folder is the auditable **Codex Evidence Pack** for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Quick Audit Index
| Artifact | What It Proves |
|---|---|
| [STAGE_SCORECARD.md](STAGE_SCORECARD.md) | Evidence-backed status across all **8 official stages**: `Understand, Plan, Build, Test, Review, Document, Ship, Automate` |
| [PROMPTS.md](PROMPTS.md) | Goal prompts, spec prompts, and review prompts with model & reasoning effort |
| [TIMELINE.md](TIMELINE.md) & [TIMELINE.json](TIMELINE.json) | Sanitized telemetry for 34 matched Codex sessions (3–4 December: 332 active minutes, 1,178 tool calls) plus 54 public Git commits through `370084b1` |
| [sessions/](sessions/) | 61 sanitized session digests for build, verification, review, and post-v0.1.0 Antigravity R&D (zero raw session IDs, zero private paths) |
| [December 19–20 Antigravity Studio & Media R&D](sessions/2026-12-20-antigravity-studio-and-media-lab-rd.md) | Full sanitized digest of Antigravity Orchestrator+Worker R&D (`v1`–`v8` cuts, `audio_qa.py`, Named Agent Profiles, Studio v3.2 UX/AX) |
| [December 19–20 release & evidence refresh](sessions/2026-12-20-release-evidence-refresh.md) | Multi-tool attribution (Codex, Antigravity, Claude, Gemini), clean-ZIP verification, timeline refresh, and CI/evidence checks |
| [December 19 HQ digest](sessions/2026-12-19-hq-release-coordination.md) | Release decisions, worker briefs and handbacks, local verification, model attribution, and the first open gate |
| [Repository structure review](sessions/2026-12-19-hq-repo-structure.md) | Primary-source comparisons, independent research handback, and the resulting documentation changes |
| [Worker 1 locked environment](sessions/2026-12-19-worker-1-uv-http.md) | Antigravity's dependency handback and Codex HQ's independent clean-checkout results |
| [Worker 2 judge walkthrough](sessions/2026-12-19-worker-2-judge-walkthrough.md) | Nested Antigravity handback, independent Codex HQ replay, verified media binding, and focused and full test results |
| [Worker 3 Goldfish review](sessions/2026-12-19-worker-3-goldfish.md) | Fresh-context verdict, clean-checkout first-preview timing, and decoded media verification |
| [Worker 4 public release preparation](sessions/2026-12-19-worker-4-public-release.md) | Release handback, clean ZIP replay, public-history checks, and packaging commands |
| [Public history and commit map](PUBLIC_HISTORY.md) | How this publication copy maps back to earlier evidence (`PUBLIC_COMMIT_MAP.tsv`) and retains development history |
| [Evidence verifier](../../scripts/check_evidence.py) & [CI workflow](../../.github/workflows/ci.yml) | Automated link, timeline, commit-map, and privacy verification plus push/PR/daily CI (verified green on GitHub Actions `ubuntu-24.04`) |
| [Milestone report](../BUILD_MILESTONE.md) and [release brief](../RELEASE_BRIEF.md) | What shipped locally, the evidence behind it, and what remains before submission |

## What the judges score

The organizer awards 30 points for lifecycle coverage and depth, 25 for how Codex was applied, and 20 for model and reasoning-effort discipline. Working result and engineering craft carry 15 points. Problem and originality carry 10. The evidence pack documents work across those categories. The submission also requires public GitHub history with `AGENTS.md` and a live URL or runnable release. [Organizer’s judging and submission rules](https://www.geeksforgeeks.org/build-with-codex-access-code#build-challenge)

## Evidence for each task

1. HQ records the decision, lifecycle stage, expected result, worker brief, base revision, and accepted context.
2. The worker returns the surface, model and effort if available, commands, outcomes, artifact or commit, and any blocker. Record failed or interrupted checks as they happened.
3. HQ verifies the handback, records what it accepted or sent back, and updates the scorecard. Use a fresh reviewer for the release walkthrough.
4. Attribute each contribution to the tool that actually did it. Record external research and review separately from Codex execution. Keep credentials, account links, and private raw transcripts outside the checked-in pack. The reader can audit the release from these checked-in files.

The committed timeline (`TIMELINE.json` and `TIMELINE.md`) preserves the 34 matched Codex sessions from December 3–4 with anonymized `session-<12hex>` identifiers and maps commits to this public checkout. December 19–20 work is recorded in the sanitized digests without automated token counts. Run `uv run --locked --python 3.11 python -m scripts.check_evidence` to verify links, timeline parity, commit resolution, and privacy guardrails locally.

## 8-Stage Coverage Summary
1. **Understand (`done`):** Demand/feasibility spikes, hardware baseline (`RTX 3050 4 GB` English `XTTS-v2`), primary-source contest checks, and `AGENTS.md` setup.
2. **Plan (`done`):** Hashed specs (`specs/SPEC-001`, `specs/SPEC-002`) with owner approval and red acceptance tests before `src/`.
3. **Build (`done`):** Scoped branches and worktrees with bounded Codex and Antigravity worker briefs, all integrated and verified on `main`.
4. **Test (`done`):** Unit, real loopback HTTP, and encoded FFmpeg/FFprobe media verification. All 203 tests pass in a fresh locked Windows checkout and from a clean ZIP extraction.
5. **Review (`done`):** Fresh-context Standards & Spec reviews across SPEC-001/SPEC-002 plus a clean-checkout Goldfish walkthrough (`PASS`, `31.438 s`). [Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md)
6. **Document (`done`):** Architecture, judge-first README, milestone report, prompt log, 34-session timeline, and 61 sanitized session digests (including the full Dec 19–20 Antigravity R&D digest) checked in.
7. **Ship (`done`):** Public GitHub repository `TentacioPro/ContentStudio` and Release `v0.1.0` (`370084b`) published with `ContentStudio-v0.1.0.zip`, `demo.mp4`, and `SHA256SUMS.txt` verified byte-for-byte signed-out.
8. **Automate (`done`):** Committed-tree release packager (`scripts/package_release.ps1`), evidence verifier (`scripts/check_evidence.py`), and GitHub Actions CI + daily schedule (`.github/workflows/ci.yml`, verified green on `ubuntu-24.04` run `50610183910`).
