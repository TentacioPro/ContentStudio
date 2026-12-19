# Codex Evidence Pack — ContentStudio

This folder is the auditable **Codex Evidence Pack** for the **GeeksforGeeks × OpenAI Build with Codex** 1-Month Challenge (`2026-11-21` → `2026-12-21`).

## Quick Audit Index
| Artifact | What It Proves |
|---|---|
| [STAGE_SCORECARD.md](STAGE_SCORECARD.md) | Coverage across all **8 official stages**: `Understand, Plan, Build, Test, Review, Document, Ship, Automate` |
| [PROMPTS.md](PROMPTS.md) | Goal prompts, spec prompts, and review prompts with model & reasoning effort |
| [TIMELINE.md](TIMELINE.md) & [TIMELINE.json](TIMELINE.json) | Generated snapshot of Codex activity and Git history through the December 4 integration |
| [sessions/](sessions/) | Sanitized session digests for build, verification, and review |
| [December 19 HQ digest](sessions/2026-12-19-hq-release-coordination.md) | Release decisions, worker briefs and handbacks, local verification, model attribution, and the first open gate |
| [Repository structure review](sessions/2026-12-19-hq-repo-structure.md) | Primary-source comparisons, independent research handback, and the resulting documentation changes |
| [Worker 1 locked environment](sessions/2026-12-19-worker-1-uv-http.md) | Antigravity's dependency handback and Codex HQ's independent clean-checkout results |
| [Worker 2 judge walkthrough](sessions/2026-12-19-worker-2-judge-walkthrough.md) | Nested Antigravity handback, independent Codex HQ replay, verified media binding, and focused and full test results |
| [Worker 3 Goldfish review](sessions/2026-12-19-worker-3-goldfish.md) | Fresh-context verdict, clean-checkout first-preview timing, and decoded media verification |
| [Worker 4 public release preparation](sessions/2026-12-19-worker-4-public-release.md) | Release handback, clean ZIP replay, public-history checks, and packaging commands |
| [Public history and commit map](PUBLIC_HISTORY.md) | How this publication copy maps back to earlier evidence and retains development history |
| [Milestone report](../BUILD_MILESTONE.md) and [release brief](../RELEASE_BRIEF.md) | What shipped locally, the evidence behind it, and what remains before submission |

## What the judges score

The organizer awards 30 points for lifecycle coverage and depth, 25 for how Codex was applied, and 20 for model and reasoning-effort discipline. Working result and engineering craft carry 15 points. Problem and originality carry 10. The evidence pack documents work across those categories. The submission also requires public GitHub history with `AGENTS.md` and a live URL or runnable release. [Organizer’s judging and submission rules](https://www.geeksforgeeks.org/build-with-codex-access-code#build-challenge)

## Evidence for each task

1. HQ records the decision, lifecycle stage, expected result, worker brief, base revision, and accepted context.
2. The worker returns the surface, model and effort if available, commands, outcomes, artifact or commit, and any blocker. Record failed or interrupted checks as they happened.
3. HQ verifies the handback, records what it accepted or sent back, and updates the scorecard. Use a fresh reviewer for the release walkthrough.
4. Attribute each contribution to the tool that actually did it. Record external research and review separately from Codex execution. Keep credentials, account links, and private raw transcripts outside the checked-in pack. The reader can audit the release from these checked-in files.

At a milestone, keep the last generated timeline until a scoped export can include its evidence. The authoring seat can run `uv run --locked python scripts/codex_evidence.py --codex-root <approved-rollout-directory>` when that input is available. The released pack uses the checked-in timeline and sanitized digests.

## 8-Stage Coverage Summary
1. **Understand:** Demand/feasibility spikes, hardware baseline (`RTX 3050 4 GB` English `XTTS-v2`), and `AGENTS.md` setup.
2. **Plan:** Hashed specs (`specs/SPEC-001`..`SPEC-00N`) with red acceptance tests before `src/`.
3. **Build:** Scoped branches and worktrees with bounded Codex and Antigravity worker briefs.
4. **Test:** Unit, real HTTP, and encoded media evidence exists for the local milestone. The judge walkthrough passed 36 focused tests and 203 overall in a separate locked checkout.
5. **Review:** A fresh reviewer followed the README and verified the release candidate from a clean checkout. The [Goldfish handback](sessions/2026-12-19-worker-3-goldfish.md) records the PASS, commands, timing, and review notes.
6. **Document:** Architecture, setup, milestone report, prompts, and evidence are checked in.
7. **Ship:** HQ prepared and verified the runnable release ZIP and optional sample. Owner approval, public release, and submission are pending.
8. **Automate:** The release script packages an explicit Git commit with overwrite protection. GitHub Actions and scheduled verification are planned.
