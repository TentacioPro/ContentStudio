# ContentStudio release brief

## Outcome

A fresh Windows checkout runs the existing SPEC-002 approval-and-preview workflow using Python 3.11, uv, and FFmpeg. The demo uses an authored fixture and needs no API keys.

## Checkout and ownership

Content Studio HQ owns scope and integration. Each Antigravity or Codex implementation worker gets one brief, one checkout, and ownership of the files listed in its brief. Gemini research workers use public sources and return a handback to HQ. Switch to a second subscription when the current seat is blocked by quota. Carry forward this brief, the verified baseline, and the last handback.

## Scope

Build and test within ContentStudio. Keep the fixtures, release instructions, and evidence in this repo or its release bundle. Keep optional downloader, TTS, and model inputs explicitly configured. The judge flow requires only the pinned environment, FFmpeg, and the released files.

## Worker 1 · Reproduce the Python environment

**Verified.** The lockfile and pytest dev group run on CPython 3.11.9. HQ independently ran 17 cases in the HTTP test module and all 195 tests overall from a clean export. The module includes the eight cases that previously stopped at startup. [Worker 1 commands and results](codex-evidence/sessions/2026-12-19-worker-1-uv-http.md)

- Read `AGENTS.md`, then `pyproject.toml`, `README.md`, `tests/test_spec002_tasks_http.py`, and `scripts/spec002_demo.py`.
- Own `pyproject.toml` and `uv.lock` for this brief. Add a locked development test dependency for pytest. Use CPython 3.11 and `uv sync --locked` in a fresh project environment. Run `tests/test_spec002_tasks_http.py`, then `uv run --locked pytest -q`. Keep the dry-run result and test logs in the handback.
- The host's old environment had FastAPI 0.116.1 with Starlette 1.10.0. All eight HTTP cases stopped at initialization. A uv dry run resolved the repo's declared runtime pins. Reproduce with that resolved set before proposing a dependency or API change.
- Route a surviving failure back to HQ with its first failing command and exact error. Preserve the cases that cover approval, retries, concurrency, and rollback.

## Worker 2 · Package the judge walkthrough

**Verified.** The walkthrough starts from an empty temporary database, accepts the authored hook and angle at the first prompt, and approves the exact displayed storyboard at the second. Codex HQ independently rendered the 36-second FFmpeg clip and matched it to approval revision 4. The focused run passed 36 tests and the full suite passed 203. [Worker 2 commands, results, and approval binding](codex-evidence/sessions/2026-12-19-worker-2-judge-walkthrough.md)

Use the [judge walkthrough](../README.md#run-the-judge-walkthrough) as the candidate for fresh-context review. It generates the preview and both sidecars locally.

## Worker 3 · Fresh-context Goldfish review

**PASS** on release candidate `c117685`. A fresh Codex reviewer followed the README from a clean detached checkout. The locked setup took **3.620 s** and the walkthrough produced an approved preview in **31.438 s**, including both manual confirmations. The reviewer decoded the clip and verified the binding. [Worker 3 handback](codex-evidence/sessions/2026-12-19-worker-3-goldfish.md)

## Worker 4 · Stage the public release

**Ready for owner review.** The proposed v0.1.0 release includes a runnable ZIP, optional standalone demo MP4, and checksums. A separate publication copy retains development history and the Codex Evidence Pack with public-safe metadata. HQ verifies the release from the extracted ZIP. [Release notes](RELEASE_NOTES.md) · [Worker 4 handback](codex-evidence/sessions/2026-12-19-worker-4-public-release.md)

## Next gate

The owner reviews the package, confirms the target GitHub repository and approves publication. Tagging and uploading to GitHub follow owner approval. The owner submits the entry.

## Worker handback

Record the base commit, commands and versions, outcomes, artifacts or changed files, the next verification point, and any blocker. Keep the handback short enough for another worker to resume from it directly.
