from copy import deepcopy
import hashlib

import pytest

from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.storyboard import (
    ContentValidationError,
    canonical_json,
    canonical_sha256,
    compile_storyboard,
    normalize_beat_input,
    normalize_hook_selection,
    normalize_ideation,
    score_candidates,
    tokenize_words,
    validate_hook_selection,
)


def sample_ideation():
    return {
        "topic": "  Cafe\u0301   Test ",
        "language": "en",
        "sources": [{"id": "r1", "text": "  One   test failed.  "}],
        "candidates": [
            {
                "id": "proof",
                "text": "  What's   in the test-run?  ",
                "hook_type": "proof_first",
                "source_ids": ["r1"],
                "trigger_phrase": "WHAT'S IN, THE TEST-RUN",
                "opening_visual": "Show the run.",
                "reward_kind": "proof",
                "reward_detail": "Read the result.",
                "investment_kind": "save",
                "investment_detail": "Keep the result.",
            },
            {
                "id": "problem",
                "text": "One report can miss one failure.",
                "hook_type": "problem",
                "source_ids": ["r1"],
            },
            {
                "id": "contrarian",
                "text": "The full report is easier to read tomorrow.",
                "hook_type": "contrarian",
            },
        ],
    }


def test_rubric_preserves_candidate_order_and_returns_stable_evidence_reasons():
    ideation = normalize_ideation(sample_ideation())
    assert ideation["topic"] == "Café Test"
    assert ideation["sources"] == [{"id": "r1", "text": "One test failed."}]
    assert ideation["candidates"][0]["text"] == "What's in the test-run?"

    expected = [
        {
            "candidate_id": "proof",
            "rubric_version": "hooked-v1",
            "source_ids": ["r1"],
            "score": 4,
            "checks": {
                "trigger": {"points": 1, "reason": "Trigger phrase matches the hook."},
                "action": {"points": 1, "reason": "An opening visual accompanies a hook of at most nine words."},
                "variable_reward": {"points": 1, "reason": "The reward has a detail and a cited source."},
                "investment": {"points": 1, "reason": "The investment has a concrete detail."},
            },
        },
        {
            "candidate_id": "problem",
            "rubric_version": "hooked-v1",
            "source_ids": ["r1"],
            "score": 0,
            "checks": {
                "trigger": {"points": 0, "reason": "The trigger phrase is missing."},
                "action": {"points": 0, "reason": "The opening visual is missing."},
                "variable_reward": {"points": 0, "reason": "The reward kind is missing."},
                "investment": {"points": 0, "reason": "The investment kind is missing."},
            },
        },
        {
            "candidate_id": "contrarian",
            "rubric_version": "hooked-v1",
            "source_ids": [],
            "score": 0,
            "checks": {
                "trigger": {"points": 0, "reason": "The trigger phrase is missing."},
                "action": {"points": 0, "reason": "The opening visual is missing."},
                "variable_reward": {"points": 0, "reason": "The reward kind is missing."},
                "investment": {"points": 0, "reason": "The investment kind is missing."},
            },
        },
    ]
    assert score_candidates(ideation) == expected
    assert score_candidates(normalize_ideation(sample_ideation())) == expected

@pytest.mark.parametrize(
    ("update", "code"),
    [
        (lambda value: value.update(candidates=value["candidates"][:2]), "candidate_count"),
        (lambda value: value["candidates"].extend([value["candidates"][0]] * 3), "candidate_count"),
        (lambda value: value["sources"].append(value["sources"][0]), "duplicate_id"),
        (lambda value: value["candidates"][1].update(id="proof"), "duplicate_id"),
        (lambda value: value["candidates"][1].update(text="WHAT'S  IN THE TEST-RUN?"), "duplicate_hook"),
        (lambda value: value["candidates"][0].update(hook_type="anecdote"), "invalid_enum"),
        (lambda value: value["candidates"][0].update(source_ids=["R1"]), "unknown_source"),
        (lambda value: value["candidates"][0].update(source_ids=[" r1 "]), "unknown_source"),
        (lambda value: value["candidates"][0].update(reward_kind="freebie"), "invalid_enum"),
        (lambda value: value["candidates"][0].update(investment_kind=None), "invalid_enum"),
        (lambda value: value["candidates"][0].update(source_ids="r1"), "invalid_list"),
        (lambda value: value["sources"][0].update(text="  "), "invalid_text"),
        (lambda value: value.update(language="EN"), "invalid_enum"),
        (lambda value: value.update(topic="\ud800"), "invalid_text"),
        (lambda value: value["candidates"][0].update(id="\ud800"), "invalid_id"),
    ],
)
def test_ideation_rejects_invalid_content(update, code):
    payload = sample_ideation()
    update(payload)
    with pytest.raises(ContentValidationError) as error:
        normalize_ideation(payload)
    assert error.value.code == code


def test_ideation_requires_a_source_even_when_all_hooks_are_unsourced():
    payload = sample_ideation()
    payload["sources"] = []
    for candidate in payload["candidates"]:
        candidate.pop("source_ids", None)

    with pytest.raises(ContentValidationError) as error:
        normalize_ideation(payload)
    assert error.value.code == "source_count"


def test_ideation_accepts_five_distinct_candidates():
    payload = sample_ideation()
    payload["candidates"].extend([
        {"id": "four", "hook_type": "problem", "text": "Find the check that failed."},
        {"id": "five", "hook_type": "proof_first", "text": "See the report for yourself."},
    ])
    assert [score["candidate_id"] for score in score_candidates(normalize_ideation(payload))] == [
        "proof", "problem", "contrarian", "four", "five",
    ]


def test_rubric_requires_a_contiguous_trigger_visual_evidence_and_investment_detail():
    payload = sample_ideation()
    payload["candidates"][0].update(
        text="One reliable rule can avoid a very long check tomorrow.",
        trigger_phrase="reliable can",
        source_ids=[],
        investment_detail="  ",
    )
    score = score_candidates(normalize_ideation(payload))[0]
    assert score["score"] == 0
    assert score["checks"] == {
        "trigger": {"points": 0, "reason": "The trigger phrase is not a contiguous word sequence in the hook."},
        "action": {"points": 0, "reason": "The hook has more than nine words."},
        "variable_reward": {"points": 0, "reason": "The reward has no cited source."},
        "investment": {"points": 0, "reason": "The investment detail is missing."},
    }


def test_rubric_requires_reward_detail_even_for_a_sourced_reward():
    payload = sample_ideation()
    payload["candidates"][0]["reward_detail"] = "  \t  "

    reward = score_candidates(normalize_ideation(payload))[0]["checks"]["variable_reward"]
    assert reward == {"points": 0, "reason": "The reward detail is missing."}


def test_action_awards_a_visual_hook_at_the_nine_word_limit():
    payload = sample_ideation()
    payload["candidates"][0]["text"] = "One exit code beats a full page of reassurance."

    action = score_candidates(normalize_ideation(payload))[0]["checks"]["action"]
    assert action["points"] == 1


def test_trigger_comparison_casefolds_the_same_unicode_tokens():
    payload = sample_ideation()
    payload["candidates"][0].update(text="Descend İndir today.", trigger_phrase="İNDIR")
    check = score_candidates(normalize_ideation(payload))[0]["checks"]["trigger"]
    assert check["points"] == 1


def test_selection_accepts_a_sourced_candidate_with_a_zero_score():
    ideation = normalize_ideation(sample_ideation())
    selection = normalize_hook_selection({"candidate_id": "problem", "angle": "  Check  the result.  "})
    assert selection == {"candidate_id": "problem", "angle": "Check the result."}
    assert validate_hook_selection(ideation, selection)["id"] == "problem"


@pytest.mark.parametrize("angle", ["   ", "Most tests pass.\nOpen the log.", "Open the log.\n", "One\u2028Two", 7])
def test_selection_normalization_rejects_blank_multiline_and_nontext_angles(angle):
    with pytest.raises(ContentValidationError) as error:
        normalize_hook_selection({"candidate_id": "problem", "angle": angle})
    assert error.value.field == "angle"


@pytest.mark.parametrize(("candidate_id", "code"), [
    ("PROOF", "unknown_candidate"),
    (" proof ", "unknown_candidate"),
    ("contrarian", "unsourced_candidate"),
])
def test_selection_requires_an_exact_known_candidate_with_evidence(candidate_id, code):
    with pytest.raises(ContentValidationError) as error:
        validate_hook_selection(normalize_ideation(sample_ideation()), {"candidate_id": candidate_id, "angle": "Inspect the report."})
    assert error.value.code == code


def test_canonical_json_encodes_normalized_unicode_and_keeps_array_order():
    topic = normalize_ideation(sample_ideation())["topic"]
    value = {"topic": topic, "order": [3, 1]}
    expected = '{"order":[3,1],"topic":"Café Test"}'.encode("utf-8")
    assert canonical_json(value) == expected
    assert canonical_sha256(value) == hashlib.sha256(expected).hexdigest()
    assert canonical_sha256({"order": [1, 3], "topic": topic}) != canonical_sha256(value)


def test_canonical_hash_preserves_exact_unicode_ids():
    def snapshot(source_id):
        payload = sample_ideation()
        payload["sources"][0]["id"] = source_id
        for candidate in payload["candidates"][:2]:
            candidate["source_ids"] = [source_id]
        return normalize_ideation(payload)["sources"]

    assert canonical_sha256(snapshot("é")) != canonical_sha256(snapshot("e\u0301"))

DEMO_SELECTION = {
    "candidate_id": "proof_first",
    "angle": "Check the exit code before you trust the summary.",
}
DEMO_BEATS = [
    {
        "phase": "hook",
        "text": "One exit code beats a page of reassurance.",
        "visual_cue": "Highlight the exit status.",
        "sfx_tag": "none",
        "duration_hint": 3,
        "source_ids": ["run-result"],
    },
    {
        "phase": "setup",
        "text": "The first batch in this example prints twelve passed. The summary looks reassuring, but a later check is still running.",
        "visual_cue": "Show the partial result.",
        "sfx_tag": "none",
        "duration_hint": 9,
        "source_ids": ["partial-run"],
    },
    {
        "phase": "payoff",
        "text": (
            "The later check fails and the full command exits with status one. Open the saved results and find the failed check. "
            "The earlier line described one batch. The exit code and results tell you how the whole run ended."
        ),
        "visual_cue": "Show the failed check and exit status together.",
        "sfx_tag": "none",
        "duration_hint": 16,
        "source_ids": ["partial-run", "run-result"],
    },
    {
        "phase": "close",
        "text": "Before you ship, keep three things together: the command you ran, its exit code, and the actual failing check.",
        "visual_cue": "Show the three-item checklist.",
        "sfx_tag": "none",
        "duration_hint": 8,
        "source_ids": [],
    },
]
DEMO_STORYBOARD = {
    "version": "storyboard-v1",
    "language": "en",
    "candidate_id": "proof_first",
    "hook_type": "proof_first",
    "rubric_version": "hooked-v1",
    "angle": "Check the exit code before you trust the summary.",
    "beats": DEMO_BEATS,
    "script": (
        "One exit code beats a page of reassurance.\n"
        "The first batch in this example prints twelve passed. The summary looks reassuring, but a later check is still running.\n"
        "The later check fails and the full command exits with status one. Open the saved results and find the failed check. "
        "The earlier line described one batch. The exit code and results tell you how the whole run ended.\n"
        "Before you ship, keep three things together: the command you ran, its exit code, and the actual failing check."
    ),
    "word_count": 86,
    "duration_seconds": 36,
}


def demo_compile_input():
    payload = sample_ideation()
    payload["sources"] = [
        {"id": "partial-run", "text": "The first batch prints twelve passed."},
        {"id": "run-result", "text": "A later check fails and the command exits with status one."},
    ]
    payload["candidates"][0].update(
        id="proof_first",
        text=" One   exit code beats a page of reassurance. ",
        source_ids=["run-result"],
    )
    payload["candidates"][1]["source_ids"] = ["partial-run"]
    opening = {"duration_hint": 3, "visual_cue": "   Highlight   the exit status. ", "sfx_tag": "none"}
    body = deepcopy(DEMO_BEATS[1:])
    body[0]["text"] = body[0]["text"].replace(". The", ".\tThe")
    del body[-1]["source_ids"]
    return payload, {"opening": opening, "body": body}


def test_compiler_emits_the_full_versioned_storyboard():
    payload, beat_input = demo_compile_input()
    storyboard = compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, beat_input)
    assert storyboard == DEMO_STORYBOARD
    another_payload, another_beat_input = demo_compile_input()
    independent = compile_storyboard(normalize_ideation(another_payload), DEMO_SELECTION, another_beat_input)
    assert canonical_sha256(storyboard) == canonical_sha256(independent)


def test_compiler_normalizes_the_angle_on_direct_calls():
    payload, draft = demo_compile_input()
    selection = {**DEMO_SELECTION, "angle": "  Check\t the exit  code before you trust the summary.  "}

    storyboard = compile_storyboard(normalize_ideation(payload), selection, draft)
    assert storyboard["angle"] == "Check the exit code before you trust the summary."


@pytest.mark.parametrize(("angle", "code"), [
    ("   ", "invalid_text"),
    ("Check the exit code.\nOpen the saved result.", "multiline_angle"),
])
def test_compiler_rejects_invalid_angles_on_direct_calls(angle, code):
    payload, draft = demo_compile_input()
    selection = {**DEMO_SELECTION, "angle": angle}

    with pytest.raises(ContentValidationError) as error:
        compile_storyboard(normalize_ideation(payload), selection, draft)
    assert error.value.code == code


@pytest.mark.parametrize(("text", "expected"), [
    ("we’re owner's 30-second 12.5", ["we’re", "owner's", "30-second", "12", "5"]),
    (" --, ' ’ ... ! _", []),
    ("‘Café’ nai\u0308ve ٣² foo--bar rock'n'roll -word-", ["Café", "naïve", "٣²", "foo", "bar", "rock'n'roll", "word"]),
])
def test_word_tokenizer_recognizes_letter_digit_runs(text, expected):
    assert tokenize_words(text) == expected


def paced_draft(seconds, counts):
    payload, draft = demo_compile_input()
    payload["candidates"][0]["text"] = " ".join(["Check"] * counts[0])
    draft["opening"]["duration_hint"] = seconds[0]
    for index, beat in enumerate(draft["body"], 1):
        beat["text"] = " ".join(["word"] * counts[index])
        beat["duration_hint"] = seconds[index]
    return payload, draft


@pytest.mark.parametrize(("seconds", "counts", "expected_seconds", "expected_words"), [
    ([3, 7, 12, 8], [9, 18, 30, 18], 30, 75),
    ([3, 10, 22, 10], [9, 27, 60, 24], 45, 120),
])
def test_compiler_accepts_inclusive_time_and_word_count_edges(seconds, counts, expected_seconds, expected_words):
    payload, draft = paced_draft(seconds, counts)
    storyboard = compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert storyboard["duration_seconds"] == expected_seconds
    assert storyboard["word_count"] == expected_words


@pytest.mark.parametrize(("seconds", "counts", "code"), [
    ([3, 6, 12, 8], [9, 18, 30, 18], "storyboard_duration"),
    ([3, 10, 22, 11], [9, 27, 60, 24], "storyboard_duration"),
    ([3, 7, 12, 8], [9, 18, 30, 17], "storyboard_word_count"),
    ([3, 10, 22, 10], [9, 27, 60, 25], "storyboard_word_count"),
    ([2, 8, 12, 8], [9, 18, 30, 18], "beat_pacing"),
    ([4, 7, 12, 8], [9, 18, 30, 18], "hook_duration"),
    ([3, 5, 14, 8], [9, 18, 30, 18], "beat_pacing"),
])
def test_compiler_rejects_excess_pacing_and_out_of_range_totals(seconds, counts, code):
    payload, draft = paced_draft(seconds, counts)
    with pytest.raises(ContentValidationError) as error:
        compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert error.value.code == code


@pytest.mark.parametrize(("update", "code"), [
    (lambda value: value["opening"].update(duration_hint=0), "beat_duration"),
    (lambda value: value["body"][0].update(duration_hint=-1), "beat_duration"),
    (lambda value: value["body"][0].update(duration_hint=9.0), "beat_duration"),
    (lambda value: value["body"][0].update(duration_hint=True), "beat_duration"),
    (lambda value: value["body"][0].update(duration_hint="9"), "beat_duration"),
    (lambda value: value["body"][1].update(source_ids=[]), "payoff_source_required"),
    (lambda value: value["body"][1].update(source_ids=["Partial-Run"]), "unknown_source"),
    (lambda value: value["body"][0].update(source_ids=["not-found"]), "unknown_source"),
    (lambda value: value["body"][-1].update(source_ids=["not-found"]), "unknown_source"),
    (lambda value: value["body"].reverse(), "phase_order"),
    (lambda value: value["body"].pop(1), "beat_count"),
    (lambda value: value["body"].extend([value["body"][1]] * 5), "beat_count"),
    (lambda value: value["body"].insert(1, value["body"][-1]), "phase_order"),
    (lambda value: value["body"][0].update(phase="opening"), "invalid_enum"),
    (lambda value: value["body"][0].update(text="   "), "invalid_text"),
    (lambda value: value["body"][0].update(text="?!"), "beat_pacing"),
    (lambda value: value["body"][0].pop("visual_cue"), "missing_field"),
    (lambda value: value["body"][0].update(visual_cue="  "), "invalid_text"),
    (lambda value: value["body"][0].update(sfx_tag="boom"), "invalid_enum"),
    (lambda value: value["opening"].update(text="Copy over the chosen hook."), "unknown_field"),
])
def test_compiler_rejects_invalid_drafts(update, code):
    payload, draft = demo_compile_input()
    update(draft)
    with pytest.raises(ContentValidationError) as error:
        compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert error.value.code == code


@pytest.mark.parametrize("missing_phase", ["setup", "payoff"])
def test_compiler_requires_both_setup_and_payoff_phases(missing_phase):
    payload, draft = demo_compile_input()
    setup, payoff, close = draft["body"]
    remaining_phase = payoff if missing_phase == "setup" else setup
    draft["body"] = [
        {**setup, "phase": remaining_phase["phase"]},
        {**payoff, "phase": remaining_phase["phase"]},
        close,
    ]

    with pytest.raises(ContentValidationError) as error:
        compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert error.value.code == "phase_order"


def test_compiler_rejects_a_second_close_in_an_otherwise_valid_phase_order():
    payload, draft = demo_compile_input()
    setup, payoff, close = draft["body"]
    draft["body"] = [
        setup,
        payoff,
        {**close, "text": "Before you ship, keep three things together.", "duration_hint": 4},
        {**close, "text": "Keep the command, its exit code, and the actual failing check.", "duration_hint": 4},
    ]

    with pytest.raises(ContentValidationError) as error:
        compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert error.value.code == "phase_order"


def test_compiler_accepts_eight_beats():
    payload, draft = demo_compile_input()
    setup, payoff, close = draft["body"]
    draft["body"] = [
        {**setup, "duration_hint": 3, "text": "The first batch in this example"},
        {**setup, "duration_hint": 3, "text": "prints twelve passed. The summary looks"},
        {**setup, "duration_hint": 3, "text": "reassuring, but a later check is still running."},
        {**payoff, "duration_hint": 5, "text": "The later check fails and the full command exits with status one."},
        {**payoff, "duration_hint": 4, "text": "Open the saved results and find the failed check."},
        {
            **payoff,
            "duration_hint": 7,
            "text": "The earlier line described one batch. The exit code and results tell you how the whole run ended.",
        },
        close,
    ]

    storyboard = compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert [beat["phase"] for beat in storyboard["beats"]] == [
        "hook", "setup", "setup", "setup", "payoff", "payoff", "payoff", "close",
    ]
    assert storyboard["duration_seconds"] == 36


def test_beat_command_normalizes_without_resolving_current_sources():
    _, draft = demo_compile_input()
    draft["body"][1]["source_ids"] = ["  Exact-ID  "]
    normalized = normalize_beat_input(draft)
    assert normalized["opening"]["visual_cue"] == "Highlight the exit status."
    assert normalized["body"][0]["text"] == DEMO_BEATS[1]["text"]
    assert normalized["body"][1]["source_ids"] == ["  Exact-ID  "]
    assert normalized["body"][-1]["source_ids"] == []


def test_compiler_preserves_editorial_order_with_multiple_beats_in_a_phase():
    payload, draft = demo_compile_input()
    _, setup, payoff, close = DEMO_BEATS
    lead = {**setup, "text": "The summary looks reassuring, but a later check is still running.", "duration_hint": 5}
    follow = {**setup, "text": "The first batch in this example prints twelve passed.", "duration_hint": 4}
    draft["body"] = [lead, follow, payoff, close]
    storyboard = compile_storyboard(normalize_ideation(payload), DEMO_SELECTION, draft)
    assert storyboard["beats"][1:3] == [lead, follow]


def test_checked_in_demo_compiles_to_the_approved_example_after_the_closing_edit():
    fixture = load_demo_fixture()
    ideation = normalize_ideation(fixture["ideation"])
    assert fixture["fixture_version"] == "spec002-demo-v1"
    assert ideation["topic"] == "The green test summary"
    assert [source["id"] for source in ideation["sources"]] == ["partial-run", "run-result"]
    selection = fixture["walkthrough"]["selection"]
    assert selection == DEMO_SELECTION
    draft = fixture["starters"][selection["candidate_id"]]
    assert draft["body"][-1]["text"] == "Save this workflow for the next time a test summary looks convincing."
    original_hash = canonical_sha256(compile_storyboard(ideation, selection, draft))

    draft["body"][-1]["text"] = fixture["walkthrough"]["edited_close_text"]
    edited = compile_storyboard(ideation, selection, draft)
    assert edited == DEMO_STORYBOARD
    assert canonical_sha256(edited) != original_hash


@pytest.mark.parametrize(("candidate_id", "source_id", "hook"), [
    ("problem", "partial-run", "Your green test summary can hide a failure."),
    ("contrarian", "partial-run", "A confident summary proves nothing about your tests."),
    ("proof_first", "run-result", "One exit code beats a page of reassurance."),
])
def test_each_demo_candidate_has_a_compilable_starter(candidate_id, source_id, hook):
    fixture = load_demo_fixture()
    selected = {"candidate_id": candidate_id, "angle": "Check the full run."}
    result = compile_storyboard(normalize_ideation(fixture["ideation"]), selected, fixture["starters"][candidate_id])
    assert result["beats"][0]["text"] == hook
    assert result["beats"][0]["source_ids"] == [source_id]
    assert result["hook_type"] == candidate_id


def test_demo_reloads_with_fresh_editable_drafts_and_no_approval():
    fixture = load_demo_fixture()
    fixture["ideation"]["sources"][0]["text"] = "A creator's new note."
    fixture["starters"]["proof_first"]["body"][-1]["text"] = "My replacement."
    fresh = load_demo_fixture()
    assert "12 passed" in fresh["ideation"]["sources"][0]["text"]
    assert fresh["starters"]["proof_first"]["body"][-1]["text"] == (
        "Save this workflow for the next time a test summary looks convincing."
    )
    assert set(fresh["ideation"]) == {"topic", "language", "sources", "candidates"}
