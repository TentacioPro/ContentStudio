---
spec_hash: 0458b1b6a57fc12f5c9f9da2225d29fb9a1f0a2f3852f413636fabc4e11edcce
---

# SPEC-002 · Storyboard compiler and human hook gate

## Goal

Give a creator three to five hook candidates with visible source references and an explainable *Hooked* score. Require the creator to choose a sourced hook and write a one-line angle before compiling an English short. Compile a 30–45 second script and ordered storyboard from that choice and the creator’s draft beats. Require an explicit approval of the current storyboard before a downstream stage can use it. The complete flow runs locally with fixture data, SQLite, and a small HTTP API.

## Non-goals

- Live trend discovery, URL fetching, fact-checking, model-generated copy, paid APIs, and multilingual support.
- React UI, hosted demo, and provider or LangGraph orchestration. Those surfaces can call the same service later.
- Voice, rendering, render-job dispatch, post-render approval, analytics ingest, and social or BlogKit exports.

## Interfaces

**Ideation.** A task carries a topic, `language` equal to `en`, at least one source note, and three to five candidates in input order. Source notes have a unique `id` and `text` containing the claim or observation the creator can check. Each candidate has a unique `id` and `text`, plus optional `source_ids`, `trigger_phrase`, `opening_visual`, `reward_kind`, `reward_detail`, `investment_kind`, and `investment_detail`. Missing optional rubric fields count as empty. All supplied source references must resolve within the same task. Candidate text must be distinct after case-folding and collapsing whitespace. Selection requires at least one source reference on the chosen candidate and a nonblank, one-line `angle` entered by the creator.

**Rubric.** Return `rubric_version` equal to `hooked-v1`, `source_ids`, and four named checks with one point or zero and a stable reason for each. Return their sum from zero to four. Keep input order and surface every score for review. Check language and evidence fields structurally. The creator reads those fields and judges whether the proof and the take are convincing.

| Check | One point when |
| --- | --- |
| Trigger | The supplied `trigger_phrase` is a nonempty contiguous word sequence in the hook text, using the same tokenizer as the compiler with case-folding. |
| Action | The candidate provides an `opening_visual` and the hook text fits in at most nine words for a captioned opening of up to three seconds. |
| Variable reward | The candidate names a `proof`, `counterexample`, or `artifact`, supplies a nonblank `reward_detail`, and cites at least one known source. |
| Investment | The candidate names a `save`, `comment`, `template`, or `next_part` and supplies a nonblank `investment_detail` for the takeaway or follow-up. |

**Compiler.** Accept an opening-beat `visual_cue`, `sfx_tag`, and `duration_hint` plus the creator’s ordered body beat drafts. The opening text is copied from the selected candidate, and its `source_ids` come from that candidate. Emit a versioned `storyboard-v1` JSON object with `language`, `candidate_id`, `angle`, `script`, `word_count`, `duration_seconds`, and `beats`. Every beat contains `phase`, `text`, `visual_cue`, `sfx_tag`, `duration_hint`, and `source_ids`. Use `hook`, followed by one or more `setup` beats, one or more `payoff` beats, and one `close` beat. Use four to eight beats total and require at least one known source reference on every payoff beat. A creator can trim, rewrite, or reorder beats within a phase before approving the result. Derive the script by joining beat text with one LF between beats and derive duration by adding the `duration_hint` values in order. The angle accompanies the artifact as editorial context.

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
| `GET /tasks/{task_id}/approved-storyboard` | Read the current approved artifact and its `revision` and `storyboard_hash`. This is the downstream handoff. |

Every mutation requires `expected_revision` in the body and an `Idempotency-Key` header. Successful commands return HTTP `200`. Use `404` for missing tasks, `422` for malformed or invalid content, and `409` for stale revision, idempotency conflicts, stale storyboard hash, or an unmet gate. Return a stable error code so callers can distinguish the conflict types. Include the current revision in stale-revision responses.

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
- Append one audit event per effective mutation, with task ID, revision, operation, `spec_hash`, `output_hash` of the resulting task view, `previous_event_hash` and `event_hash`. The first event has a null previous hash. For command, task view, storyboard, and event hashes, hash canonical UTF-8 JSON with sorted keys, preserved array order, no insignificant whitespace or trailing LF, and NFC text emitted as Unicode. Hash the storyboard object alone to produce `storyboard_hash`. Define `event_hash` over the event fields other than `event_hash` itself. An identical storyboard can reproduce its hash, so the approved handoff also checks current task state.
- Use only cleared, original fixture text for committed examples. Keep creator notes, content, and SQLite files in local storage. Audit events carry fingerprints and revision metadata, without raw source text or storyboard copy.

## Tempting but wrong

- Treating the top score or a default hook as human selection skips the creator’s point of view.
- Storing a permanent `approved` flag lets later source and beat edits inherit a decision for a different draft.
- Treating a replay response as the handoff can resurrect old content after approval was invalidated. Read the current approved-artifact endpoint when consuming a storyboard.
- Estimating runtime from total words alone misses an overcrowded opening and misplaced closing beat.

## Acceptance tests

1. **Rubric and sourcing.** Feed three to five known candidates. Compare exact reasons and scores over repeated runs. Cover all four criteria, a tie, missing evidence, and a punctuation or case variation in the trigger. Reject duplicate IDs or normalized hooks, unknown source IDs, and candidate counts outside the bounds. Assert that choosing a lower-scoring sourced candidate with a valid angle succeeds and that a blank or multiline angle, unknown candidate, or unsourced choice fails.
2. **Compilation.** Compile a valid, original fixture after explicit selection. Assert the exact opening text, angle, provenance, beat field values, joined script, seconds and word count. Compile the same input in independent tasks and compare storyboard hashes. Test the word tokenizer, inclusive total-time and word-count edges, a hook with a hint above three seconds or too many words for its hint, nonpositive or non-integer hints, missing payoff evidence, phase order, missing cues and unknown tags via the public compiler or service.
3. **Gate order.** Through real HTTP with a file-backed SQLite database, create a task, try compiling before selection, choose a hook, compile a draft, try approval with a mismatched hash, then approve and retrieve the artifact. Assert handoff returns `409` before approval, including when the draft is valid or a candidate scored four. Assert a different task cannot use the first task’s approval.
4. **Revisions.** Edit a beat after approval and assert the chosen hook stays current, the approved handoff closes, and the replacement draft needs approval. Re-approve and change a source claim under the same source ID. Assert both gates close, even if the hook and beat wording can be restored. Exercise reselecting or editing the angle, stale writes, and normalized no-ops. Invalid edits must leave an existing approval usable.
5. **Idempotency and restart.** Across independent HTTP requests and database connections, retry an identical write, reuse a key with a different payload, and race two different writes with the same expected revision. Verify the stored result and one event per effective mutation. Assert independent tasks may reuse a key. After restarting with the same SQLite file, replay an older success and confirm the current handoff still follows the current approval. Recompute hashes from cleared test inputs and validate event linkage, including the absence of events for rejected operations. Exercise rollback by making the audit insert fail and verify no partial state or key reservation persists.
6. **Verification scope.** Start with red tests at the compiler boundary and real HTTP boundary. Run the full pytest suite after each approved merge. Browser flow belongs to SPEC-005. Use the existing SPEC-001 media verification as the baseline while the storyboard ends at the approved-artifact seam.

## Work order

Build the rubric and compiler first so the state-machine worker can consume their public contract without duplicating validation. Integrate the audited task service and HTTP boundary second. Use a cleared sample topic from ideation through the approved storyboard response as the handoff to the next spec.
