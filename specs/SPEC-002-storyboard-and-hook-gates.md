---
spec_hash: 8b69ef7989291d5e086ebffada4c9451c2fab9511035f3f3cbdb9b61a79c8afc
---

# SPEC-002 · Storyboard compiler and human hook gate

## Goal

Give a creator three to five hook candidates with visible source references, an explainable *Hooked* score, and starter beats they can edit. Require the creator to choose a sourced hook and write a one-line angle before compiling a 30–45 second English storyboard. Require explicit approval before handing the current storyboard to media or export. Prove the path locally with one original demo story, from source notes through both approvals to a matching captions-only MP4. Use that same story for the first export fixture in SPEC-003.

## Non-goals

- Live trend discovery, URL fetching, fact-checking, model-generated copy, paid APIs, and multilingual support.
- React UI, hosted demo, and provider or LangGraph orchestration. Those surfaces can call the same service later.
- Voice, on-demand media rendering, render-job dispatch, post-render approval, analytics ingest, and social or BlogKit exports. Media work in SPEC-002 is limited to building and checking the one demo fixture with the SPEC-001 FFmpeg path.

## Interfaces

**Ideation.** A task carries a topic, `language` equal to `en`, at least one source note, and three to five candidates in input order. Source notes have a unique `id` and `text` containing the claim or observation the creator can check. Each candidate has a unique `id`, `text`, and a stable `hook_type` of `problem`, `contrarian`, or `proof_first`, plus optional `source_ids`, `trigger_phrase`, `opening_visual`, `reward_kind`, `reward_detail`, `investment_kind`, and `investment_detail`. Missing optional rubric fields count as empty. All supplied source references must resolve within the same task. Candidate text must be distinct after case-folding and collapsing whitespace. Selection requires at least one source reference on the chosen candidate and a nonblank, one-line `angle` entered by the creator.

**Demo starter.** Provide one versioned, checked-in fixture with a topic, original source notes, three sourced hooks, and editable opening and body beat inputs for each hook. Loading the fixture supplies options and a starting draft. The creator chooses the hook, enters an angle, edits the beats, and approves the compiled result through the ordinary commands. Keep the starter inputs separate from the stored approval state so every new task starts at `awaiting_hook`. The fixture loader is the source of suggestions for this milestone.

**Rubric.** Return `rubric_version` equal to `hooked-v1`, `source_ids`, and four named checks with one point or zero and a stable reason for each. Return their sum from zero to four. Keep input order and surface every score for review. Check language and evidence fields structurally. The creator reads those fields and judges whether the proof and the take are convincing.

| Check | One point when |
| --- | --- |
| Trigger | The supplied `trigger_phrase` is a nonempty contiguous word sequence in the hook text, using the same tokenizer as the compiler with case-folding. |
| Action | The candidate provides an `opening_visual` and the hook text fits in at most nine words for a captioned opening of up to three seconds. |
| Variable reward | The candidate names a `proof`, `counterexample`, or `artifact`, supplies a nonblank `reward_detail`, and cites at least one known source. |
| Investment | The candidate names a `save`, `comment`, `template`, or `next_part` and supplies a nonblank `investment_detail` for the takeaway or follow-up. |

**Compiler.** Accept an opening-beat `visual_cue`, `sfx_tag`, and `duration_hint` plus the creator’s ordered body beat drafts. The opening text is copied from the selected candidate, and its `source_ids` come from that candidate. Emit a versioned `storyboard-v1` JSON object with `language`, `candidate_id`, `hook_type`, `rubric_version`, `angle`, `script`, `word_count`, `duration_seconds`, and `beats`. Every beat contains `phase`, `text`, `visual_cue`, `sfx_tag`, `duration_hint`, and `source_ids`. Use `hook`, followed by one or more `setup` beats, one or more `payoff` beats, and one `close` beat. Use four to eight beats total and require at least one known source reference on every payoff beat. A creator can trim, rewrite, or reorder beats within a phase before approving the result. Derive the script by joining beat text with one LF between beats and derive duration by adding the `duration_hint` values in order. Keep the creator’s angle alongside the script so they can check that their beat edits express it.

- Require nonblank spoken text and visual cues, with `sfx_tag` from `none`, `whoosh`, `pop`, or `chime`. Tags are labels for a later render adapter. Beat source lists default to empty when optional.
- Use positive whole seconds per beat, one to three seconds for the hook, and 30–45 seconds total, inclusive. Cap each beat at three spoken words per second. Require 75–120 spoken words across the script, inclusive. A word is a run of Unicode letters or digits with optional internal straight or curly apostrophes or hyphens between runs. Count `we’re`, `owner's`, and `30-second` as one word each. Count `12.5` as two. Punctuation alone yields zero words. Timings are editorial estimates.
- Normalize content strings to Unicode NFC, trim and collapse consecutive whitespace to a single space, and preserve case and punctuation. Check that the creator’s angle occupies one line before collapsing whitespace. Compare source IDs and candidate IDs exactly. Reject malformed fields and unknown enum values. The script preserves normalized beat wording, including the selected hook.

**Local service.** Expose the state and validators through one task service backed by SQLite WAL and a thin FastAPI/Pydantic adapter. Use a caller-supplied task ID, with files kept in an ignored `*.local.*` path. Commands return the resulting task view with the current `revision`, state, rubric scores, and any current choice or storyboard. Use these routes as the test seam for consumers and integration tests.

| Route | JSON command or response |
| --- | --- |
| `PUT /tasks/{task_id}/ideation` | Submit or replace topic, language, sources, and candidates. Send `expected_revision: 0` for creation. |
| `POST /tasks/{task_id}/hook-selection` | Choose a current `candidate_id` and submit a one-line `angle`. |
| `PUT /tasks/{task_id}/storyboard` | Compile and save a storyboard draft using the selected hook and the supplied opening and body fields. |
| `POST /tasks/{task_id}/storyboard-approval` | Approve the current draft by sending its `storyboard_hash` from the task view. |
| `GET /tasks/{task_id}` | Read the current task view, including the current draft for editorial review. |
| `GET /tasks/{task_id}/approved-storyboard` | Read the current approved artifact and its approval receipt. This is the downstream handoff. |

Every mutation requires `expected_revision` in the body and an `Idempotency-Key` header. Successful commands return HTTP `200`. Use `404` for missing tasks, `422` for malformed or invalid content, and `409` for stale revision, idempotency conflicts, stale storyboard hash, or an unmet gate. Return a stable error code so callers can distinguish the conflict types. Include the current revision in stale-revision responses.

**Approved handoff.** Return the full storyboard, the normalized snapshot of its referenced source notes for local consumers, and a receipt with `task_id`, `approved_revision`, `storyboard_hash`, `source_snapshot_hash`, `candidate_id`, `hook_type`, and `rubric_version`. `approved_revision` is the revision created by the approval command. Form the source snapshot from the union of source IDs cited in the approved beats, ordered by ID. Its digest covers both the ID and text of every included note using the same canonical JSON as the storyboard. Use the receipt fields for manifests and analytics linkage. Keep the raw source snapshot in local state unless cleared for publication.

**Preview and export.** Build one captions-only FFmpeg MP4 from the approved demo storyboard using the existing SPEC-001 render and QA primitives. Derive caption text and estimated timing from the actual beat text and durations. Use generated audio and keep visual cues as storyboard directions. Record `storyboard_hash`, `source_snapshot_hash`, the MP4's `media_sha256`, and `render_mode` equal to `captions_only` in the asset metadata. Store the two content hashes independently of task ID so a fresh demo task can use the pre-rendered asset after approving that exact content. Match both hashes before associating the asset with the current approval receipt.

- A current storyboard without a matching approved asset can show its beat preview. Any pre-rendered clip shown alongside it is labeled **Sample video**. A sample clip is available for reference and is ineligible for the current task’s final approval or export. SPEC-005 owns the UI for this behavior.
- SPEC-003 owns the final-preview approval, bound to the current receipt and exact QA-passing `media_sha256`, and includes that identity and render mode in the first export manifest. Use the SPEC-002 demo story as its first export fixture. Check that the receipt and media are still current when final approval or export commits. A new storyboard approval or replacement media requires fresh final-preview approval. SPEC-004 joins imported retention results through the published item’s export identity to its stable hook type and approved revision.

## Invariants

| Command | Legal transition and effect |
| --- | --- |
| Create or replace ideation | Creation starts at revision 1 in `awaiting_hook`. An effective change to the normalized topic, sources, or candidate set/order returns the task to `awaiting_hook` and clears the hook choice, draft and approval. |
| Select a hook and angle | Requires current ideation and a valid choice. The first selection or a change to the choice or angle moves to `hook_selected`, clears any draft and storyboard approval, and requires the creator to review the new story. |
| Compile or edit | Requires an explicitly selected hook. A new or changed draft moves to `storyboard_draft` and clears previous storyboard approval. Keep the current hook and angle. |
| Approve storyboard | Requires a current storyboard and an exact hash match. Moves from `storyboard_draft` to `storyboard_approved`. Reapproving the same current artifact is a no-op. The handoff is available only while this approval is current. |

- Each effective, successful mutation increments the task revision by one. Exact repeats with current revision and equivalent normalized content are no-ops. Revising content away and back still requires fresh approval. Score, candidate order, compilation, reads, retries, and failures confer no approval. A valid low-scoring candidate stays selectable, subject to the source and angle requirements.
- Scope idempotency keys to the task. After checking request shape and normalizing content, fingerprint the operation, expected revision, and payload. An identical replay returns the original success and its revision even after later edits. A reused key with a different fingerprint returns `409`. Check replay before validating the command against current task state. Reserve keys for successful commands, including no-ops. Failures leave the task, key store, and audit chain intact.
- Serialize the revision check, state mutation, idempotency record, and event insert in a single SQLite transaction. Two different effective writes against the same revision can produce at most one success; identical concurrent retries converge on one stored result. After restart the current state, replay behavior, and audit chain stay available.
- Append one audit event per effective mutation, with task ID, revision, operation, `spec_hash`, `output_hash` of the resulting task view, `previous_event_hash` and `event_hash`. The first event has a null previous hash. For command, task view, storyboard, source snapshot, and event hashes, hash canonical UTF-8 JSON with sorted keys, preserved array order, no insignificant whitespace or trailing LF, and NFC text emitted as Unicode. Hash the storyboard object alone to produce `storyboard_hash`. Define `event_hash` over the event fields other than `event_hash` itself. An identical storyboard can reproduce its hash, so the approved handoff also checks current task state.
- A historical receipt identifies past approval. Only the current approved receipt can bind media for the task. An edit to beat text or timing invalidates its storyboard approval. Editing a cited source under the same ID also changes the snapshot digest on subsequent approval, even if storyboard wording is restored. Restoring both hashes allows reusing matching media after fresh approval and creates a new receipt.
- Use only cleared, original fixture text for committed examples. Keep creator notes, content, and SQLite files in local storage. Audit events carry fingerprints and revision metadata, without raw source text or storyboard copy.

## Tempting but wrong

- Treating the top score or a default hook as human selection skips the creator’s point of view.
- Storing a permanent `approved` flag lets later source and beat edits inherit a decision for a different draft.
- Treating a replay response as the handoff can resurrect old content after approval was invalidated. Read the current approved-artifact endpoint when consuming a storyboard.
- Estimating runtime from total words alone misses an overcrowded opening and misplaced closing beat.
- Showing the nearest sample as the current preview obscures what the creator actually approved.

## Demo story fixture

Use **The green test summary** as the first story, based on an original simulated run. Source note `partial-run` says the first batch prints “12 passed” and a later check fails. Source note `run-result` records exit status 1 and a saved result identifying the failed check. Offer these three sourced hooks and editable starters.

| Hook type | Candidate | Source |
| --- | --- | --- |
| `problem` | Your green test summary can hide a failure. | `partial-run` |
| `contrarian` | A confident summary proves nothing about your tests. | `partial-run` |
| `proof_first` | One exit code beats a page of reassurance. | `run-result` |

The fixture acceptance walkthrough explicitly chooses `proof_first` with the angle “Check the exit code before you trust the summary.” Start with the closing suggestion “Save this workflow for the next time a test summary looks convincing.” Edit it to the concrete checklist below before approving. The fixture totals 36 seconds. Set each `sfx_tag` to `none` and use the note IDs shown for the source lists.

| Phase | Seconds | Approved text | Visual cue | Sources |
| --- | ---: | --- | --- | --- |
| Hook | 3 | One exit code beats a page of reassurance. | Highlight the exit status. | `run-result` |
| Setup | 9 | The first batch in this example prints twelve passed. The summary looks reassuring, but a later check is still running. | Show the partial result. | `partial-run` |
| Payoff | 16 | The later check fails and the full command exits with status one. Open the saved results and find the failed check. The earlier line described one batch. The exit code and results tell you how the whole run ended. | Show the failed check and exit status together. | `partial-run`, `run-result` |
| Close | 8 | Before you ship, keep three things together: the command you ran, its exit code, and the actual failing check. | Show the three-item checklist. | |

## Acceptance tests

1. **Rubric and sourcing.** Feed three to five known candidates. Compare exact reasons and scores over repeated runs. Cover all four criteria, a tie, missing evidence, and a punctuation or case variation in the trigger. Reject duplicate IDs or normalized hooks, unknown hook types or source IDs, and candidate counts outside the bounds. Assert that choosing a lower-scoring sourced candidate with a valid angle succeeds and that a blank or multiline angle, unknown candidate, or unsourced choice fails.
2. **Compilation.** Compile a valid, original fixture after explicit selection. Assert the exact opening text, angle, provenance, beat field values, joined script, seconds and word count. Compile the same input in independent tasks and compare storyboard hashes. Test the word tokenizer, inclusive total-time and word-count edges, a hook with a hint above three seconds or too many words for its hint, nonpositive or non-integer hints, missing payoff evidence, phase order, missing cues and unknown tags via the public compiler or service.
3. **Gate order.** Through real HTTP with a file-backed SQLite database, create a task, try compiling before selection, choose a hook, compile a draft, try approval with a mismatched hash, then approve and retrieve the artifact. Assert handoff returns `409` before approval, including when the draft is valid or a candidate scored four. Assert a different task cannot use the first task’s approval.
4. **Revisions.** Edit a beat after approval and assert the chosen hook stays current, the approved handoff closes, and the replacement draft needs approval. Re-approve and change a source claim under the same source ID. Assert both gates close, even if the hook and beat wording can be restored. Exercise reselecting or editing the angle, stale writes, and normalized no-ops. Invalid edits must leave an existing approval usable.
5. **Idempotency and restart.** Across independent HTTP requests and database connections, retry an identical write, reuse a key with a different payload, and race two different writes with the same expected revision. Verify the stored result and one event per effective mutation. Assert independent tasks may reuse a key. After restarting with the same SQLite file, replay an older success and confirm the current handoff still follows the current approval. Recompute hashes from cleared test inputs and validate event linkage, including the absence of events for rejected operations. Exercise rollback by making the audit insert fail and verify no partial state or key reservation persists.
6. **One real demo story.** Load the cleared starter into a fresh task through the normal service, select the hook, enter the angle, edit the closing beat, approve the compiled storyboard, and read the receipt. Assert the API returns the expected script, durations, hook metadata, and independently recomputed source digest. Build and decode the captions-only MP4. Check that the ordered caption text matches the approved beats, word times stay within their corresponding beat, the clip is 1080 × 1920 and 36 seconds within one frame, and encoded audio passes the SPEC-001 loudness check. Inspect decoded frames at the opening, payoff, and edited close. Verify the recorded content and MP4 hashes against the approved artifact and encoded bytes.
7. **Preview binding and downstream handoff.** In a second demo task, approve the same content and check that it can bind the same media under a different receipt. Edit and approve a beat, then restore the wording and change a cited source under its existing ID. Exercise both mismatch cases and confirm they cannot bind the original clip to the current receipt. Confirm a receipt from an older revision is ineligible even if the current task restores the same content. In SPEC-003, exercise final-preview approval and export using the same fixture and reject a changed receipt or media hash. In SPEC-005, verify the storyboard preview and sample-video label for an edited story.

## Work order

Start with red tests at the compiler and real HTTP boundaries. Build the rubric and compiler first so the state-machine worker can consume their public contract without duplicating validation. Integrate the audited service and approval receipt, then run the single demo story through the FFmpeg fixture path and hand the checked asset and receipt contract to SPEC-003. Run the full pytest suite after each approved merge. On the first public PR, run the suite in a clean CI environment with FFmpeg and FFprobe installed and confirm that the media tests execute.
