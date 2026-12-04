"""Normalize and score the editorial inputs for SPEC-002 storyboards."""

import hashlib
import json
import unicodedata


RUBRIC_VERSION = "hooked-v1"
HOOK_TYPES = {"problem", "contrarian", "proof_first"}
REWARD_KINDS = {"proof", "counterexample", "artifact"}
INVESTMENT_KINDS = {"save", "comment", "template", "next_part"}
OPTIONAL_TEXT = ("trigger_phrase", "opening_visual", "reward_detail", "investment_detail")
DIRECTION_FIELDS = {"visual_cue", "sfx_tag", "duration_hint"}
SFX_TAGS = {"none", "whoosh", "pop", "chime"}
BODY_PHASE_ORDER = {"setup": 0, "payoff": 1, "close": 2}


class ContentValidationError(ValueError):
    """An invalid command field or reference."""

    def __init__(self, code: str, field: str, message: str):
        super().__init__(message)
        self.code = code
        self.field = field


def _fields(value, field: str, required: set[str], optional=()):
    if not isinstance(value, dict):
        raise ContentValidationError("invalid_object", field, "Expected an object.")
    missing = required - value.keys()
    if missing:
        name = min(missing)
        raise ContentValidationError("missing_field", name, f"{name} is required.")
    if value.keys() - required - set(optional):
        raise ContentValidationError("unknown_field", field, f"Unexpected fields in {field}.")
    return value


def _unicode_string(value, field: str, code: str) -> str:
    if not isinstance(value, str):
        raise ContentValidationError(code, field, "Expected a string.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ContentValidationError(code, field, "Expected valid Unicode text.") from error
    return value


def _text(value, field: str, *, allow_empty=False, single_line=False) -> str:
    value = _unicode_string(value, field, "invalid_text")
    if single_line and value and value.splitlines() != [value]:
        raise ContentValidationError("multiline_angle", field, "Use a one-line angle.")
    normalized = " ".join(unicodedata.normalize("NFC", value).split())
    if not normalized and not allow_empty:
        raise ContentValidationError("invalid_text", field, "Expected nonblank text.")
    return normalized


def _identifier(value, field: str) -> str:
    value = _unicode_string(value, field, "invalid_id")
    if not value.strip():
        raise ContentValidationError("invalid_id", field, "Expected a nonblank string identifier.")
    return value


def _enum(value, field: str, options: set[str]) -> str:
    if not isinstance(value, str) or value not in options:
        raise ContentValidationError("invalid_enum", field, f"Unknown value for {field}.")
    return value


def _items(value, field: str) -> list:
    if not isinstance(value, list):
        raise ContentValidationError("invalid_list", field, "Expected a list.")
    return value


def _source_ids(value) -> list[str]:
    return [_identifier(item, "source_ids") for item in _items(value, "source_ids")]


def _check_source_ids(source_ids: list[str], known_ids: set[str]) -> None:
    if any(source_id not in known_ids for source_id in source_ids):
        raise ContentValidationError("unknown_source", "source_ids", "Every source reference must resolve.")


def normalize_ideation(payload: dict) -> dict:
    """Validate a complete ideation command and return its normalized content."""
    _fields(payload, "ideation", {"topic", "language", "sources", "candidates"})
    topic = _text(payload["topic"], "topic")
    language = _enum(payload["language"], "language", {"en"})

    sources = []
    known_ids = set()
    for source in _items(payload["sources"], "sources"):
        _fields(source, "source", {"id", "text"})
        source_id = _identifier(source["id"], "source.id")
        if source_id in known_ids:
            raise ContentValidationError("duplicate_id", "sources", "Source IDs must be unique.")
        known_ids.add(source_id)
        sources.append({"id": source_id, "text": _text(source["text"], "source.text")})
    if not sources:
        raise ContentValidationError("source_count", "sources", "At least one source note is required.")

    input_candidates = _items(payload["candidates"], "candidates")
    if not 3 <= len(input_candidates) <= 5:
        raise ContentValidationError("candidate_count", "candidates", "Supply three to five hook candidates.")
    candidates = []
    candidate_ids = set()
    candidate_texts = set()
    for candidate in input_candidates:
        normalized = _normalize_candidate(candidate, known_ids)
        candidate_id = normalized["id"]
        folded_text = normalized["text"].casefold()
        if candidate_id in candidate_ids:
            raise ContentValidationError("duplicate_id", "candidates", "Candidate IDs must be unique.")
        if folded_text in candidate_texts:
            raise ContentValidationError("duplicate_hook", "candidates", "Candidate text must be distinct.")
        candidate_ids.add(candidate_id)
        candidate_texts.add(folded_text)
        candidates.append(normalized)

    return {"topic": topic, "language": language, "sources": sources, "candidates": candidates}


def _normalize_candidate(candidate: dict, known_ids: set[str]) -> dict:
    _fields(
        candidate,
        "candidate",
        {"id", "text", "hook_type"},
        (*OPTIONAL_TEXT, "source_ids", "reward_kind", "investment_kind"),
    )
    source_ids = _source_ids(candidate.get("source_ids", []))
    _check_source_ids(source_ids, known_ids)
    return {
        "id": _identifier(candidate["id"], "candidate.id"),
        "text": _text(candidate["text"], "candidate.text"),
        "hook_type": _enum(candidate["hook_type"], "hook_type", HOOK_TYPES),
        "source_ids": source_ids,
        **{field: _text(candidate.get(field, ""), field, allow_empty=True) for field in OPTIONAL_TEXT},
        "reward_kind": _enum(candidate.get("reward_kind", ""), "reward_kind", REWARD_KINDS | {""}),
        "investment_kind": _enum(candidate.get("investment_kind", ""), "investment_kind", INVESTMENT_KINDS | {""}),
    }


def tokenize_words(text: str) -> list[str]:
    """Split NFC text into runs of letters or digits, allowing internal apostrophes and hyphens."""
    text = unicodedata.normalize("NFC", text)
    words = []
    start = None
    for index, character in enumerate(text):
        if character.isalpha() or character.isdigit():
            if start is None:
                start = index
            continue
        if start is None:
            continue
        if character in "'’-" and index + 1 < len(text):
            following = text[index + 1]
            if following.isalpha() or following.isdigit():
                continue
        words.append(text[start:index])
        start = None
    if start is not None:
        words.append(text[start:])
    return words


def _trigger_reason(candidate: dict, hook_words: list[str]) -> str:
    phrase = [word.casefold() for word in tokenize_words(candidate["trigger_phrase"])]
    if not phrase:
        return "The trigger phrase is missing."
    if not any(hook_words[index:index + len(phrase)] == phrase for index in range(len(hook_words))):
        return "The trigger phrase is not a contiguous word sequence in the hook."
    return ""


def _action_reason(candidate: dict, hook_words: list[str]) -> str:
    if not candidate["opening_visual"]:
        return "The opening visual is missing."
    if len(hook_words) > 9:
        return "The hook has more than nine words."
    return ""


def _reward_reason(candidate: dict) -> str:
    if not candidate["reward_kind"]:
        return "The reward kind is missing."
    if not candidate["reward_detail"]:
        return "The reward detail is missing."
    if not candidate["source_ids"]:
        return "The reward has no cited source."
    return ""


def _investment_reason(candidate: dict) -> str:
    if not candidate["investment_kind"]:
        return "The investment kind is missing."
    if not candidate["investment_detail"]:
        return "The investment detail is missing."
    return ""


def _check(failure_reason: str, success_reason: str) -> dict:
    return {"points": int(not failure_reason), "reason": failure_reason or success_reason}


def score_candidates(ideation: dict) -> list[dict]:
    """Score every candidate from normalized ideation in input order."""
    scores = []
    for candidate in ideation["candidates"]:
        hook_words = tokenize_words(candidate["text"])
        checks = {
            "trigger": _check(
                _trigger_reason(candidate, [word.casefold() for word in hook_words]),
                "Trigger phrase matches the hook.",
            ),
            "action": _check(
                _action_reason(candidate, hook_words),
                "An opening visual accompanies a hook of at most nine words.",
            ),
            "variable_reward": _check(
                _reward_reason(candidate),
                "The reward has a detail and a cited source.",
            ),
            "investment": _check(
                _investment_reason(candidate),
                "The investment has a concrete detail.",
            ),
        }
        scores.append({
            "candidate_id": candidate["id"],
            "rubric_version": RUBRIC_VERSION,
            "source_ids": candidate["source_ids"].copy(),
            "score": sum(check["points"] for check in checks.values()),
            "checks": checks,
        })
    return scores


def normalize_hook_selection(payload: dict) -> dict:
    """Validate and normalize selection content before checking current candidates."""
    _fields(payload, "hook selection", {"candidate_id", "angle"})
    angle = _text(payload["angle"], "angle", single_line=True)
    return {"candidate_id": _identifier(payload["candidate_id"], "candidate_id"), "angle": angle}


def validate_hook_selection(ideation: dict, selection: dict) -> dict:
    """Return the sourced candidate identified by a normalized selection."""
    for candidate in ideation["candidates"]:
        if candidate["id"] == selection["candidate_id"]:
            if not candidate["source_ids"]:
                raise ContentValidationError("unsourced_candidate", "candidate_id", "The selected hook needs a source.")
            return candidate
    raise ContentValidationError("unknown_candidate", "candidate_id", "The selected candidate does not exist.")


def canonical_json(value) -> bytes:
    """Encode schema-normalized JSON as sorted, compact UTF-8 with exact identifiers."""
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(value) -> str:
    """Hash the canonical UTF-8 representation of schema-normalized JSON."""
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _normalize_beat_directions(value: dict) -> dict:
    duration = value["duration_hint"]
    if type(duration) is not int or duration < 1:
        raise ContentValidationError("beat_duration", "duration_hint", "Use positive whole seconds.")
    return {
        "visual_cue": _text(value["visual_cue"], "visual_cue"),
        "sfx_tag": _enum(value["sfx_tag"], "sfx_tag", SFX_TAGS),
        "duration_hint": duration,
    }


def normalize_beat_input(payload: dict) -> dict:
    """Normalize a draft command independently of a task's sources and hook."""
    _fields(payload, "storyboard draft", {"opening", "body"})
    opening = _fields(payload["opening"], "opening", DIRECTION_FIELDS)
    opening = _normalize_beat_directions(opening)
    if opening["duration_hint"] > 3:
        raise ContentValidationError("hook_duration", "duration_hint", "The hook may take at most three seconds.")

    input_body = _items(payload["body"], "body")
    if not 3 <= len(input_body) <= 7:
        raise ContentValidationError("beat_count", "body", "Use four to eight beats including the hook.")

    body = []
    for draft in input_body:
        _fields(draft, "body beat", DIRECTION_FIELDS | {"phase", "text"}, {"source_ids"})
        beat = {
            "phase": _enum(draft["phase"], "phase", set(BODY_PHASE_ORDER)),
            "text": _text(draft["text"], "beat.text"),
            **_normalize_beat_directions(draft),
            "source_ids": _source_ids(draft.get("source_ids", [])),
        }
        if beat["phase"] == "payoff" and not beat["source_ids"]:
            raise ContentValidationError("payoff_source_required", "source_ids", "Each payoff needs a source.")
        body.append(beat)

    phases = [beat["phase"] for beat in body]
    if (
        set(phases) != BODY_PHASE_ORDER.keys()
        or phases.count("close") != 1
        or phases != sorted(phases, key=BODY_PHASE_ORDER.get)
    ):
        raise ContentValidationError(
            "phase_order", "body", "Use one or more setup beats, one or more payoff beats, then one close.",
        )
    return {"opening": opening, "body": body}


def compile_storyboard(ideation: dict, selection: dict, beat_input: dict) -> dict:
    """Compile normalized ideation, a hook selection, and editable draft inputs."""
    selection = normalize_hook_selection(selection)
    chosen = validate_hook_selection(ideation, selection)
    draft = normalize_beat_input(beat_input)
    beats = [
        {
            "phase": "hook",
            "text": chosen["text"],
            **draft["opening"],
            "source_ids": chosen["source_ids"].copy(),
        },
        *draft["body"],
    ]

    known_ids = {source["id"] for source in ideation["sources"]}
    word_count = 0
    duration_seconds = 0
    for beat in beats:
        _check_source_ids(beat["source_ids"], known_ids)
        beat_words = len(tokenize_words(beat["text"]))
        seconds = beat["duration_hint"]
        if not 1 <= beat_words <= 3 * seconds:
            raise ContentValidationError(
                "beat_pacing", "beat.text", "Each beat must have spoken words and at most three words per second.",
            )
        word_count += beat_words
        duration_seconds += seconds

    if not 30 <= duration_seconds <= 45:
        raise ContentValidationError("storyboard_duration", "body", "The draft must last 30 to 45 seconds.")
    if not 75 <= word_count <= 120:
        raise ContentValidationError("storyboard_word_count", "body", "The draft must contain 75 to 120 words.")

    return {
        "version": "storyboard-v1",
        "language": ideation["language"],
        "candidate_id": chosen["id"],
        "hook_type": chosen["hook_type"],
        "rubric_version": RUBRIC_VERSION,
        "angle": selection["angle"],
        "script": "\n".join(beat["text"] for beat in beats),
        "word_count": word_count,
        "duration_seconds": duration_seconds,
        "beats": beats,
    }
