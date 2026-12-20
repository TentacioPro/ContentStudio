# ContentStudio engineering milestone

**Abishek · Solo build · December 19, 2026**

Local prototype with a judge walkthrough verified from a clean checkout. The v0.1.0 package is built and verified locally.

## Why I built it

Short-form videos often start with scattered notes, a promising source, and several possible hooks. I wanted a workflow where the creator could choose the angle, review the exact storyboard, and know which revision produced the video. That matters when a claim or closing line changes between drafting and rendering.

I used Meta AI to explore two connected ideas. One grew into BlogKit Pro, a dashboard prototype for repurposing, blog publishing workflows, and search and answer engine checks. The other put a LangChain harness, an Instagram channel, market research, and analytics in one proposed studio. That larger idea raised a practical question. What could I let someone run and verify in a short demo? I kept the human choice of hook, storyboard approval, and a preview tied to that approval. BlogKit’s blog checks informed a later export tier alongside four social formats. See `DESIGN_IDEAS_AND_HOOKED_FRAMEWORK.md` and `ARCHITECTURE_AND_SPECS.md`.

## What works

1. An authored source fixture supplies candidate hooks. The creator picks a hook and records their own angle.
2. A Python compiler converts the script into a storyboard with explicit beats and timing. A local FastAPI service stores the selections and revisions in SQLite.
3. The creator approves a specific storyboard revision. The service issues a receipt tied to that revision and its sources. A relevant edit invalidates stale approval.
4. The render command uses that receipt to generate the matching captions-only preview. It checks the encoded video and records the binding between the media and approved storyboard.

The service was tested for concurrent writes, idempotent retries, and rollback when an audit write fails. I used Codex to implement scoped changes, reviewed them in fresh sessions, and recorded the tests, model choices, and resulting commits in the evidence pack. See `../specs/SPEC-002-storyboard-and-hook-gates.md`, `codex-evidence/PROMPTS.md`, and `codex-evidence/STAGE_SCORECARD.md`.

## Results I can show

| Check | Recorded result |
| --- | --- |
| Local voice feasibility | The best completed XTTS-v2 run peaked at **3.905 GB** of device memory against a **3.8 GB** budget on an RTX 3050 Laptop GPU. I chose the FFmpeg captions-only path for the demo. |
| Caption experiment | Faster-whisper small.en matched **80 of 80** words on the one authored narration fixture. Re-transcription after encoding matched all 80 again, with a maximum timing shift of **40 ms**. |
| Approval-bound demo | The approved revision produced a **36-second**, **1080 × 1920** H.264/AAC clip with **86 timed words**. The encoded result measured **−16.01 LUFS** and **−6.9 dBTP**. It passed a full decode and visual checks at the opening, payoff, and close. |
| Clean-checkout preflight | On December 19, an export of tracked source rendered and decoded the separate 36-second fallback with its bundled inputs and FFmpeg. The checkout also loaded its packaged demo fixture. |
| Judge walkthrough | Antigravity implemented the two-confirmation CLI. Codex HQ replayed it from an empty database in **8.28 seconds** after setup, with piped confirmations. The encoded preview matched the storyboard, source snapshot, and receipt for revision 4. Denial and end of input produced no media. HQ passed **203 tests** overall. [Worker 2 verification](codex-evidence/sessions/2026-12-19-worker-2-judge-walkthrough.md) |
| Tests | In the December 19 unmanaged environment, eight HTTP cases stopped at FastAPI startup due to incompatible installed versions. After Worker 1 locked the project environment with uv, Antigravity and Codex HQ each passed **17 cases** in the HTTP test module and **195 tests** overall from fresh environments. The 17 include the eight previously blocked cases. |

The two caption counts refer to different fixtures. The 80-word result is from the local narration experiment. The 86-word clip is the approved storyboard demo. These measurements describe technical verification on authored samples. Audience retention and workflow adoption still need a pilot. See `codex-evidence/SPEC-001-spike.md` and `codex-evidence/STAGE_SCORECARD.md`.

## Release scope

The [README](../README.md#run-the-judge-walkthrough) gives the startup command for the locked environment and the judge walkthrough. The walkthrough uses local Python packages and FFmpeg. A fresh Codex reviewer passed the release candidate on December 19. Optional creator tools and locally installed models belong behind explicit configuration. The React studio, five-channel export, retention feedback, and release automation remain planned.

The GeeksforGeeks × OpenAI challenge asks for a public repository with commit history and `AGENTS.md`, a Codex evidence pack, and a live URL or runnable release. The working submission target is December 21, one month after the November 21 workshop. [Build with Codex organizer rules](https://www.geeksforgeeks.org/build-with-codex-access-code#build-challenge)

## What I would discuss in an interview

I can walk through the trade-off between local inference and a reliable demo, the revision checks that prevent stale approvals, and the tests that exercise retries and concurrent writes. The project also shows how I used Codex to generate work, review it against explicit acceptance criteria, and keep a record that another engineer can verify.
