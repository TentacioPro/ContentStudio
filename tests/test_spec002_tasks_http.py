import hashlib
import json
import os
import socket
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from copy import deepcopy
from http.client import HTTPConnection

import pytest
import uvicorn

from contentstudio.api import create_app
from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.tasks import DatabasePathError, TaskService


SPEC_HASH = "8b69ef7989291d5e086ebffada4c9451c2fab9511035f3f3cbdb9b61a79c8afc"
APPROVAL_GATE = {"code": "storyboard_approval_required"}
IDEATION = {
    "topic": "Café test summary",
    "language": "en",
    "sources": [
        {"id": "run-result", "text": "The command exits with status 1 and saves results."},
        {"id": "partial-run", "text": "The first batch prints 12 passed before a later failure."},
        {"id": "unused", "text": "The run used the default test configuration."},
    ],
    "candidates": [
        {
            "id": "proof",
            "text": "One exit code beats a page of reassurance.",
            "hook_type": "proof_first",
            "source_ids": ["run-result"],
            "trigger_phrase": "EXIT CODE",
            "opening_visual": "Highlight the exit status.",
            "reward_kind": "proof",
            "reward_detail": "Read the exit status and saved results.",
            "investment_kind": "save",
            "investment_detail": "Save the three-item checklist.",
        },
        {
            "id": "alternate",
            "text": "Your green test summary can hide a failure.",
            "hook_type": "problem",
            "source_ids": ["partial-run"],
        },
        {"id": "unsourced", "text": "A confident summary proves nothing about your tests.", "hook_type": "contrarian"},
    ],
}
SELECTION = {"candidate_id": "proof", "angle": "Check the exit code before you trust the summary."}
DRAFT = {
    "opening": {"visual_cue": "Highlight the exit status.", "sfx_tag": "none", "duration_hint": 3},
    "body": [
        {
            "phase": "setup",
            "text": (
                "The first batch says twelve tests passed. "
                "It is easy to stop reading there when you have a release waiting."
            ),
            "visual_cue": "Frame the first result line.",
            "sfx_tag": "none",
            "duration_hint": 9,
        },
        {
            "phase": "payoff",
            "text": (
                "The later check fails and the full command exits with status one. "
                "Open the saved results and find the failed check. The earlier line described one batch. "
                "The exit code and results tell you how the whole run ended."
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
        },
    ],
}


@contextmanager
def serve(database):
    config = uvicorn.Config(create_app(database), loop="asyncio", ws="none", log_level="critical")
    server = uvicorn.Server(config)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        host, port = listener.getsockname()
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while thread.is_alive() and not server.started and time.monotonic() < deadline:
                time.sleep(0.01)
            assert server.started, "The loopback HTTP server did not start"
            yield host, port
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), "The loopback HTTP server did not stop"


@pytest.fixture
def database(tmp_path):
    return tmp_path / "spec002.local.sqlite3"


@pytest.fixture
def http(database):
    with serve(database) as address:
        yield address


def request(http, method, path, body=None, key=None, *, duplicate_key=False):
    connection = HTTPConnection(*http, timeout=10)
    try:
        connection.putrequest(method, f"/tasks/{path}")
        encoded = None
        if body is not None:
            encoded = body if isinstance(body, bytes) else json.dumps(body).encode()
            connection.putheader("Content-Type", "application/json")
            connection.putheader("Content-Length", str(len(encoded)))
        if key is not None:
            connection.putheader("Idempotency-Key", key)
        if duplicate_key:
            connection.putheader("Idempotency-Key", "additional-key")
        connection.endheaders(encoded)
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def command(http, task_id, operation, revision, key, payload):
    method = "PUT" if operation in {"ideation", "storyboard"} else "POST"
    return request(http, method, f"{task_id}/{operation}", {"expected_revision": revision, **payload}, key)


def success(result, revision, state):
    status, body = result
    assert status == 200, body
    assert (body["revision"], body["state"]) == (revision, state)
    return body


def create_draft(http, task_id):
    success(command(http, task_id, "ideation", 0, "ideate", IDEATION), 1, "awaiting_hook")
    success(command(http, task_id, "hook-selection", 1, "select", SELECTION), 2, "hook_selected")
    return success(command(http, task_id, "storyboard", 2, "draft", DRAFT), 3, "storyboard_draft")


def approve(http, task_id, draft, key):
    return command(
        http, task_id, "storyboard-approval", draft["revision"], key, {"storyboard_hash": draft["storyboard_hash"]}
    )


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def audit_events(database, task_id):
    with closing(sqlite3.connect(database)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT * FROM audit_events WHERE task_id = ? ORDER BY revision", (task_id,))
        return [dict(row) for row in rows]


def test_http_requires_explicit_selection_and_exact_approval_hash(http):
    assert request(http, "GET", "missing") == (404, {"code": "task_not_found"})
    assert request(http, "GET", "missing/approved-storyboard") == (404, {"code": "task_not_found"})
    assert command(http, "missing", "hook-selection", 0, "select", SELECTION) == (
        404, {"code": "task_not_found"}
    )

    created = success(command(http, "story", "ideation", 0, "create", IDEATION), 1, "awaiting_hook")
    assert created["rubric_scores"][0]["score"] == 4
    assert created["selection"] is None
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    assert command(http, "story", "storyboard", 1, "draft", DRAFT) == (409, {"code": "hook_selection_required"})
    assert command(http, "story", "storyboard-approval", 1, "approve", {"storyboard_hash": "0" * 64}) == (
        409, {"code": "storyboard_required"}
    )

    selected = success(command(http, "story", "hook-selection", 1, "select", SELECTION), 2, "hook_selected")
    assert selected["selection"] == SELECTION
    draft = success(command(http, "story", "storyboard", 2, "draft", DRAFT), 3, "storyboard_draft")
    assert request(http, "GET", "story") == (200, draft)
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    assert command(http, "story", "storyboard-approval", 3, "approve", {"storyboard_hash": "0" * 64}) == (
        409, {"code": "stale_storyboard_hash"}
    )

    approved = success(approve(http, "story", draft, "approve"), 4, "storyboard_approved")
    assert approved["storyboard_hash"] == digest(draft["storyboard"])
    snapshot = [IDEATION["sources"][1], IDEATION["sources"][0]]
    assert request(http, "GET", "story/approved-storyboard") == (
        200,
        {
            "storyboard": approved["storyboard"],
            "source_snapshot": snapshot,
            "receipt": {
                "task_id": "story",
                "approved_revision": 4,
                "storyboard_hash": digest(draft["storyboard"]),
                "source_snapshot_hash": digest(snapshot),
                "candidate_id": "proof",
                "hook_type": "proof_first",
                "rubric_version": "hooked-v1",
            },
        },
    )
    other_draft = create_draft(http, "other")
    assert other_draft["storyboard_hash"] == draft["storyboard_hash"]
    assert request(http, "GET", "other/approved-storyboard") == (409, APPROVAL_GATE)
    success(approve(http, "other", other_draft, "approve"), 4, "storyboard_approved")
    _, other_handoff = request(http, "GET", "other/approved-storyboard")
    assert other_handoff["receipt"]["task_id"] == "other"
    assert other_handoff["receipt"]["source_snapshot_hash"] == digest(snapshot)


def test_http_rejects_malformed_envelope_without_reserving_key(http):
    path = "story/ideation"
    valid = {"expected_revision": 0, **IDEATION}
    for malformed in (
        IDEATION,
        {"expected_revision": True, **IDEATION},
        {"expected_revision": "0", **IDEATION},
        {"expected_revision": 0.0, **IDEATION},
        {"expected_revision": -1, **IDEATION},
        {**valid, "unknown": "field"},
        [valid],
        b'{"expected_revision":',
        b'{"topic":"\xff"}',
    ):
        status, error = request(http, "PUT", path, malformed, "attempt")
        assert (status, error.get("code")) == (422, "invalid_request")
    assert request(http, "PUT", path, {**valid, "topic": "\ud800"}, "attempt")[0] == 422
    assert request(http, "PUT", path, valid)[0] == 422
    assert request(http, "PUT", path, valid, "   ")[0] == 422
    assert request(http, "PUT", path, valid, "attempt", duplicate_key=True)[0] == 422
    status, error = command(http, "story", "ideation", 0, "attempt", {**IDEATION, "candidates": []})
    assert status == 422
    assert isinstance(error["code"], str)
    success(request(http, "PUT", path, valid, "attempt"), 1, "awaiting_hook")


def test_revision_changes_close_only_the_affected_gates(http, database):
    draft = create_draft(http, "story")
    initial = success(approve(http, "story", draft, "approve"), 4, "storyboard_approved")
    _, original = request(http, "GET", "story/approved-storyboard")
    normalized_ideation = {**IDEATION, "topic": "  Cafe\u0301   test summary "}
    normalized_choice = {**SELECTION, "angle": "  Check   the exit code before you trust the summary.  "}
    equivalent_draft = deepcopy(DRAFT)
    equivalent_draft["body"][-1]["text"] = f"  {DRAFT['body'][-1]['text'].replace(' ', '  ')}  "
    for operation, payload, key in (
        ("ideation", normalized_ideation, "same-ideation"),
        ("hook-selection", normalized_choice, "same-hook"),
        ("storyboard", equivalent_draft, "same-draft"),
        ("storyboard-approval", {"storyboard_hash": draft["storyboard_hash"]}, "same-approval"),
    ):
        assert command(http, "story", operation, 4, key, payload) == (200, initial)
    assert command(http, "story", "ideation", 4, "same-ideation", {**IDEATION, "topic": "Changed"}) == (
        409, {"code": "idempotency_conflict"}
    )

    changed_draft = deepcopy(DRAFT)
    changed_draft["body"][-1]["text"] = DRAFT["body"][-1]["text"].replace("Before you ship", "Before you publish")
    invalid_draft = deepcopy(DRAFT)
    invalid_draft["body"][1]["source_ids"] = []
    assert command(http, "story", "storyboard", 4, "edit", invalid_draft)[0] == 422
    assert command(http, "story", "hook-selection", 4, "choose", {**SELECTION, "candidate_id": "unsourced"})[0] == 422
    assert request(http, "GET", "story/approved-storyboard") == (200, original)
    assert command(http, "story", "storyboard", 3, "stale", changed_draft) == (
        409, {"code": "stale_revision", "current_revision": 4}
    )

    edited = success(command(http, "story", "storyboard", 4, "edit", changed_draft), 5, "storyboard_draft")
    assert edited["selection"] == SELECTION
    assert edited["storyboard_hash"] != original["receipt"]["storyboard_hash"]
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    success(approve(http, "story", edited, "approve-edit"), 6, "storyboard_approved")
    _, wording_change = request(http, "GET", "story/approved-storyboard")
    assert wording_change["receipt"]["source_snapshot_hash"] == original["receipt"]["source_snapshot_hash"]

    changed_ideation = deepcopy(IDEATION)
    changed_ideation["sources"][0]["text"] = "The command exits with status 1 and saves a report."
    replaced = success(command(http, "story", "ideation", 6, "source-edit", changed_ideation), 7, "awaiting_hook")
    assert replaced["selection"] is None
    assert replaced["storyboard"] is None
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    assert command(http, "story", "storyboard", 7, "draft-new-source", DRAFT) == (
        409, {"code": "hook_selection_required"}
    )
    success(command(http, "story", "hook-selection", 7, "choose-source", SELECTION), 8, "hook_selected")
    restored_draft = success(command(http, "story", "storyboard", 8, "draft-new-source", DRAFT), 9, "storyboard_draft")
    assert restored_draft["storyboard_hash"] == original["receipt"]["storyboard_hash"]
    success(approve(http, "story", restored_draft, "approve-new-source"), 10, "storyboard_approved")
    _, source_change = request(http, "GET", "story/approved-storyboard")
    assert source_change["receipt"]["source_snapshot_hash"] != original["receipt"]["source_snapshot_hash"]

    success(command(http, "story", "ideation", 10, "restore-source", IDEATION), 11, "awaiting_hook")
    success(command(http, "story", "hook-selection", 11, "choose-restored", SELECTION), 12, "hook_selected")
    draft_again = success(command(http, "story", "storyboard", 12, "draft-restored", DRAFT), 13, "storyboard_draft")
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    success(approve(http, "story", draft_again, "approve-restored"), 14, "storyboard_approved")
    _, restored = request(http, "GET", "story/approved-storyboard")
    assert restored["storyboard"] == original["storyboard"]
    assert restored["source_snapshot"] == original["source_snapshot"]
    assert restored["receipt"] == {**original["receipt"], "approved_revision": 14}

    edited_choice = {**SELECTION, "angle": "Keep the exit code with your test results."}
    choice = success(command(http, "story", "hook-selection", 14, "choose", edited_choice), 15, "hook_selected")
    assert choice["selection"] == edited_choice
    assert choice["storyboard"] is None
    assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
    lower_scoring = {**SELECTION, "candidate_id": "alternate"}
    success(command(http, "story", "hook-selection", 15, "choose-lower", lower_scoring), 16, "hook_selected")
    assert len(audit_events(database, "story")) == 16


def test_http_replays_old_success_without_reopening_handoff(database):
    with serve(database) as http:
        draft = create_draft(http, "story")
        approved = success(approve(http, "story", draft, "approve"), 4, "storyboard_approved")
        assert approve(http, "story", draft, "approve") == (200, approved)
        assert command(http, "story", "storyboard", 3, "approve", DRAFT) == (409, {"code": "idempotency_conflict"})
        reapproval = {"storyboard_hash": draft["storyboard_hash"]}
        assert command(http, "story", "storyboard-approval", 4, "approve", reapproval) == (
            409, {"code": "idempotency_conflict"}
        )
        invalidated = success(
            command(http, "story", "ideation", 4, "replace", {**IDEATION, "topic": "New topic"}), 5, "awaiting_hook"
        )
    before_restart = audit_events(database, "story")
    assert len(before_restart) == 5

    with serve(database) as http:
        assert approve(http, "story", draft, "approve") == (200, approved)
        equivalent = {**IDEATION, "topic": " Cafe\u0301   test summary "}
        original = success(command(http, "story", "ideation", 0, "ideate", equivalent), 1, "awaiting_hook")
        assert original["ideation"]["topic"] == "Café test summary"
        assert command(http, "story", "storyboard", 2, "draft", DRAFT) == (200, draft)
        assert request(http, "GET", "story") == (200, invalidated)
        assert request(http, "GET", "story/approved-storyboard") == (409, APPROVAL_GATE)
        success(command(http, "other", "ideation", 0, "approve", IDEATION), 1, "awaiting_hook")
    assert audit_events(database, "story") == before_restart
    with closing(sqlite3.connect(database)) as connection:
        stored = connection.execute(
            "SELECT fingerprint FROM idempotency_records WHERE task_id = ? AND idempotency_key = ?",
            ("story", "select"),
        ).fetchone()
    assert stored == (digest({"operation": "hook-selection", "expected_revision": 1, "payload": SELECTION}),)


@pytest.mark.parametrize("identical", [False, True], ids=["competing", "identical"])
def test_concurrent_writes_use_one_revision_and_one_audit_event(http, database, identical):
    created = success(command(http, "story", "ideation", 0, "create", IDEATION), 1, "awaiting_hook")
    barrier = threading.Barrier(2)

    def compete(key, payload):
        barrier.wait(timeout=5)
        return command(http, "story", "hook-selection", 1, key, payload)

    other_key = "choose" if identical else "competing-choice"
    other_choice = SELECTION if identical else {**SELECTION, "candidate_id": "alternate"}
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(compete, "choose", SELECTION)
        second = executor.submit(compete, other_key, other_choice)
        outcomes = [first.result(), second.result()]

    status, current = request(http, "GET", "story")
    assert status == 200
    if identical:
        assert outcomes == [(200, current), (200, current)]
    else:
        assert (200, current) in outcomes
        assert (409, {"code": "stale_revision", "current_revision": 2}) in outcomes

    events = audit_events(database, "story")
    assert len(events) == 2
    previous_hash = None
    for event, view, operation in zip(events, (created, current), ("ideation", "hook-selection"), strict=True):
        expected_fields = {
            "task_id": "story",
            "revision": view["revision"],
            "operation": operation,
            "spec_hash": SPEC_HASH,
            "output_hash": digest(view),
            "previous_event_hash": previous_hash,
        }
        previous_hash = digest(expected_fields)
        assert event == {**expected_fields, "event_hash": previous_hash}


def test_audit_insert_failure_rolls_back_state_and_key(http, database):
    created = success(command(http, "story", "ideation", 0, "create", IDEATION), 1, "awaiting_hook")
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        connection.execute(
            "CREATE TRIGGER reject_audit BEFORE INSERT ON audit_events "
            "WHEN NEW.revision = 2 BEGIN SELECT RAISE(ABORT, 'test audit failure'); END"
        )
    status, _ = command(http, "story", "hook-selection", 1, "choose", SELECTION)
    assert status == 500
    assert request(http, "GET", "story") == (200, created)
    assert len(audit_events(database, "story")) == 1

    with closing(sqlite3.connect(database)) as connection:
        connection.execute("DROP TRIGGER reject_audit")
    replacement = {**SELECTION, "candidate_id": "alternate"}
    selected = success(command(http, "story", "hook-selection", 1, "choose", replacement), 2, "hook_selected")
    assert selected["selection"] == replacement
    assert len(audit_events(database, "story")) == 2


def test_http_runs_the_cleared_demo_through_both_approval_gates(http):
    fixture = load_demo_fixture()
    expected_sources = [
        {
            "id": "partial-run",
            "text": "In the original simulated test run, the first batch prints “12 passed” and a later check fails.",
        },
        {
            "id": "run-result",
            "text": "The simulated command exits with status 1, and the saved result identifies the failed check.",
        },
    ]
    expected_hooks = [
        ("problem", "problem", "Your green test summary can hide a failure.", ["partial-run"]),
        ("contrarian", "contrarian", "A confident summary proves nothing about your tests.", ["partial-run"]),
        ("proof_first", "proof_first", "One exit code beats a page of reassurance.", ["run-result"]),
    ]
    created = success(command(http, "demo", "ideation", 0, "ideate", fixture["ideation"]), 1, "awaiting_hook")
    assert created["ideation"]["topic"] == "The green test summary"
    assert created["ideation"]["sources"] == expected_sources
    assert [
        (hook["id"], hook["hook_type"], hook["text"], hook["source_ids"])
        for hook in created["ideation"]["candidates"]
    ] == expected_hooks
    assert created["selection"] is None
    assert request(http, "GET", "demo/approved-storyboard") == (409, APPROVAL_GATE)

    selection = fixture["walkthrough"]["selection"]
    beats = fixture["starters"][selection["candidate_id"]]
    assert beats["body"][-1]["text"] == "Save this workflow for the next time a test summary looks convincing."
    beats["body"][-1]["text"] = fixture["walkthrough"]["edited_close_text"]
    assert command(http, "demo", "storyboard", 1, "draft", beats) == (409, {"code": "hook_selection_required"})
    selected = success(command(http, "demo", "hook-selection", 1, "select", selection), 2, "hook_selected")
    assert selected["selection"] == {
        "candidate_id": "proof_first",
        "angle": "Check the exit code before you trust the summary.",
    }

    draft = success(command(http, "demo", "storyboard", 2, "draft", beats), 3, "storyboard_draft")
    storyboard = draft["storyboard"]
    assert storyboard["script"] == (
        "One exit code beats a page of reassurance.\n"
        "The first batch in this example prints twelve passed. The summary looks reassuring, "
        "but a later check is still running.\n"
        "The later check fails and the full command exits with status one. Open the saved results and find the failed "
        "check. The earlier line described one batch. The exit code and results tell you how the whole run ended.\n"
        "Before you ship, keep three things together: the command you ran, its exit code, and the actual failing check."
    )
    assert (storyboard["word_count"], storyboard["duration_seconds"]) == (86, 36)
    assert [(beat["phase"], beat["duration_hint"], beat["source_ids"]) for beat in storyboard["beats"]] == [
        ("hook", 3, ["run-result"]),
        ("setup", 9, ["partial-run"]),
        ("payoff", 16, ["partial-run", "run-result"]),
        ("close", 8, []),
    ]
    assert (storyboard["version"], storyboard["language"], storyboard["angle"]) == (
        "storyboard-v1", "en", "Check the exit code before you trust the summary."
    )
    assert (storyboard["candidate_id"], storyboard["hook_type"], storyboard["rubric_version"]) == (
        "proof_first", "proof_first", "hooked-v1"
    )
    assert request(http, "GET", "demo/approved-storyboard") == (409, APPROVAL_GATE)

    success(approve(http, "demo", draft, "approve"), 4, "storyboard_approved")
    assert request(http, "GET", "demo/approved-storyboard") == (
        200,
        {
            "storyboard": storyboard,
            "source_snapshot": expected_sources,
            "receipt": {
                "task_id": "demo",
                "approved_revision": 4,
                "storyboard_hash": digest(storyboard),
                "source_snapshot_hash": digest(expected_sources),
                "candidate_id": "proof_first",
                "hook_type": "proof_first",
                "rubric_version": "hooked-v1",
            },
        },
    )


@pytest.fixture
def git_worktree(tmp_path):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / ".git").write_text("gitdir: ../repository/.git/worktrees/checkout\n", encoding="utf-8")
    (checkout / "pyproject.toml").write_text('[project]\nname = "contentstudio"\n', encoding="utf-8")
    return checkout


def test_checkout_rejects_unignored_database_before_creating_files(git_worktree, monkeypatch):
    monkeypatch.chdir(git_worktree)

    with pytest.raises(ValueError, match=r"\*\.local\.\*"):
        create_app("tasks.sqlite3")

    assert not list(git_worktree.glob("tasks.sqlite3*"))


def test_checkout_rejects_resolved_database_before_creating_parents(git_worktree):
    path = git_worktree / ".." / git_worktree.name / "private" / "tasks.sqlite3"

    with pytest.raises(ValueError, match=r"\*\.local\.\*"):
        create_app(path)

    assert not (git_worktree / "private").exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows aliases file and directory names at creation")
@pytest.mark.parametrize(
    "relative_database",
    [
        pytest.param("tasks.local.", id="final-period"),
        pytest.param("tasks.local. ", id="final-space"),
        pytest.param("nested.local./test.db", id="parent-period"),
        pytest.param("nested.local. /test.db", id="parent-space"),
        pytest.param("tasks.sqlite3:notes.local.sqlite3", id="alternate-stream"),
    ],
)
def test_checkout_rejects_windows_path_aliases_before_creating_any_files(git_worktree, relative_database):
    initial_entries = set(git_worktree.iterdir())

    with pytest.raises(DatabasePathError):
        create_app(git_worktree / relative_database)

    assert set(git_worktree.iterdir()) == initial_entries


def test_checkout_accepts_the_ignored_default_database(git_worktree, monkeypatch):
    monkeypatch.chdir(git_worktree)

    service = TaskService()
    service.execute("story", "ideation", 0, "create", IDEATION)

    assert (git_worktree / "contentstudio.local.sqlite3").is_file()
    assert service.get_task("story")["revision"] == 1


def test_checkout_accepts_an_external_scratch_database(git_worktree, tmp_path, monkeypatch):
    monkeypatch.chdir(git_worktree)
    scratch_root = tmp_path / "other-project"
    scratch_root.mkdir()
    (scratch_root / ".git").mkdir()
    (scratch_root / "pyproject.toml").write_text('[project]\nname = "other-project"\n', encoding="utf-8")
    scratch = scratch_root / "scratch" / "tasks.sqlite3"

    service = TaskService(scratch)
    service.execute("story", "ideation", 0, "create", IDEATION)

    assert scratch.is_file()
    assert service.get_task("story")["revision"] == 1
