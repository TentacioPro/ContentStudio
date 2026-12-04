"""SQLite-backed editorial tasks and the current approval handoff."""

import json
import os
import re
import sqlite3
import tomllib
from contextlib import closing
from pathlib import Path

from contentstudio.storyboard import (
    canonical_json,
    canonical_sha256,
    compile_storyboard,
    normalize_beat_input,
    normalize_hook_selection,
    normalize_ideation,
    score_candidates,
    validate_hook_selection,
)

DEFAULT_DATABASE_PATH = Path("contentstudio.local.sqlite3")
SPEC_HASH = "8b69ef7989291d5e086ebffada4c9451c2fab9511035f3f3cbdb9b61a79c8afc"
NORMALIZERS = {
    "ideation": normalize_ideation,
    "hook-selection": normalize_hook_selection,
    "storyboard": normalize_beat_input,
}
APPROVAL_OPERATION = "storyboard-approval"
EMPTY_STORYBOARD = {"storyboard": None, "storyboard_hash": None}

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT NOT NULL PRIMARY KEY,
    view_json BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS idempotency_records (
    task_id TEXT NOT NULL REFERENCES tasks (task_id),
    idempotency_key TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    response_json BLOB NOT NULL,
    PRIMARY KEY (task_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS audit_events (
    task_id TEXT NOT NULL REFERENCES tasks (task_id),
    revision INTEGER NOT NULL,
    operation TEXT NOT NULL,
    spec_hash TEXT NOT NULL,
    output_hash TEXT NOT NULL,
    previous_event_hash TEXT,
    event_hash TEXT NOT NULL,
    PRIMARY KEY (task_id, revision)
);
"""


class DatabasePathError(ValueError):
    """A database path could leave creator data in a ContentStudio checkout."""


def _is_contentstudio_checkout(directory: Path) -> bool:
    if not (directory / ".git").exists():
        return False
    try:
        with (directory / "pyproject.toml").open("rb") as settings:
            project = tomllib.load(settings).get("project")
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return False
    return isinstance(project, dict) and project.get("name") == "contentstudio"


def _resolve_database_path(database_path: str | Path) -> Path:
    """Keep the database and its sidecars under an ignored checkout path."""
    path = Path(database_path).resolve()
    for directory in path.parents:
        if _is_contentstudio_checkout(directory):
            parts = path.relative_to(directory).parts
            # Win32 can trim suffixes or interpret a colon as an alternate data stream.
            if os.name == "nt" and any(part.endswith((" ", ".")) or ":" in part for part in parts):
                raise DatabasePathError(
                    "Windows database paths inside ContentStudio need components without colons, "
                    "trailing spaces, or trailing periods."
                )
            if not any(".local." in part for part in parts):
                raise DatabasePathError("A database path inside ContentStudio must match *.local.*.")
    return path


class TaskError(Exception):
    """A stable task error shared by local callers and the HTTP adapter."""

    def __init__(self, status_code: int, code: str, **details):
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.details = details


def _require_nonblank(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise TaskError(422, "invalid_request", field=field)
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise TaskError(422, "invalid_request", field=field) from None


def _normalize_payload(operation: str, payload: dict) -> dict:
    if operation == APPROVAL_OPERATION:
        if not isinstance(payload, dict) or payload.keys() != {"storyboard_hash"}:
            raise TaskError(422, "invalid_request", field="storyboard_hash")
        digest = payload["storyboard_hash"]
        if not isinstance(digest, str) or re.fullmatch(r"[a-f0-9]{64}", digest) is None:
            raise TaskError(422, "invalid_request", field="storyboard_hash")
        return {"storyboard_hash": digest}

    if not isinstance(operation, str) or operation not in NORMALIZERS:
        raise TaskError(422, "invalid_request", field="operation")
    return NORMALIZERS[operation](payload)


def _command_changes(view: dict, operation: str, payload: dict) -> dict:
    if operation == "ideation":
        if view.get("ideation") == payload:
            return {}
        return {
            "state": "awaiting_hook",
            "ideation": payload,
            "rubric_scores": score_candidates(payload),
            "selection": None,
            **EMPTY_STORYBOARD,
        }

    if operation == "hook-selection":
        validate_hook_selection(view["ideation"], payload)
        if view["selection"] == payload:
            return {}
        return {"state": "hook_selected", "selection": payload, **EMPTY_STORYBOARD}

    if operation == "storyboard":
        if view["selection"] is None:
            raise TaskError(409, "hook_selection_required")
        storyboard = compile_storyboard(view["ideation"], view["selection"], payload)
        if view["storyboard"] == storyboard:
            return {}
        return {
            "state": "storyboard_draft",
            "storyboard": storyboard,
            "storyboard_hash": canonical_sha256(storyboard),
        }

    if view["storyboard"] is None:
        raise TaskError(409, "storyboard_required")
    if view["storyboard_hash"] != payload["storyboard_hash"]:
        raise TaskError(409, "stale_storyboard_hash")
    if view["state"] == "storyboard_approved":
        return {}
    return {"state": "storyboard_approved"}


def _read_task(connection: sqlite3.Connection, task_id: str) -> dict | None:
    row = connection.execute("SELECT view_json FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
    return json.loads(row[0]) if row else None


def _append_event(connection: sqlite3.Connection, task_id: str, operation: str, view: dict) -> None:
    previous = connection.execute(
        "SELECT event_hash FROM audit_events WHERE task_id = ? ORDER BY revision DESC LIMIT 1",
        (task_id,),
    ).fetchone()
    event = {
        "task_id": task_id,
        "revision": view["revision"],
        "operation": operation,
        "spec_hash": SPEC_HASH,
        "output_hash": canonical_sha256(view),
        "previous_event_hash": previous[0] if previous else None,
    }
    event["event_hash"] = canonical_sha256(event)
    connection.execute(
        """
        INSERT INTO audit_events (
            task_id, revision, operation, spec_hash, output_hash, previous_event_hash, event_hash
        ) VALUES (
            :task_id, :revision, :operation, :spec_hash, :output_hash, :previous_event_hash, :event_hash
        )
        """,
        event,
    )


class TaskService:
    """Execute local commands and read current SQLite task views."""

    def __init__(self, database_path: str | Path = DEFAULT_DATABASE_PATH):
        self._database_path = _resolve_database_path(database_path)
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
            if mode != "wal":
                raise sqlite3.OperationalError("The task database requires WAL mode.")
            connection.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database_path, timeout=10)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def execute(
        self, task_id: str, operation: str, expected_revision: int, idempotency_key: str, payload: dict
    ) -> dict:
        """Apply one command or return the exact task view from an earlier success."""
        _require_nonblank(task_id, "task_id")
        _require_nonblank(idempotency_key, "Idempotency-Key")
        if type(expected_revision) is not int or expected_revision < 0:
            raise TaskError(422, "invalid_request", field="expected_revision")
        normalized = _normalize_payload(operation, payload)
        try:
            fingerprint = canonical_sha256({
                "operation": operation,
                "expected_revision": expected_revision,
                "payload": normalized,
            })
        except UnicodeEncodeError:
            raise TaskError(422, "invalid_request", field="body") from None

        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            replay = connection.execute(
                "SELECT fingerprint, response_json FROM idempotency_records WHERE task_id = ? AND idempotency_key = ?",
                (task_id, idempotency_key),
            ).fetchone()
            if replay:
                if replay[0] != fingerprint:
                    raise TaskError(409, "idempotency_conflict")
                return json.loads(replay[1])

            view = _read_task(connection, task_id)
            if view is None:
                if operation != "ideation" or expected_revision != 0:
                    raise TaskError(404, "task_not_found")
                view = {"task_id": task_id, "revision": 0}
            if view["revision"] != expected_revision:
                raise TaskError(409, "stale_revision", current_revision=view["revision"])

            changes = _command_changes(view, operation, normalized)
            if changes:
                view = {**view, **changes, "revision": view["revision"] + 1}
            response = canonical_json(view)
            if changes:
                connection.execute(
                    """
                    INSERT INTO tasks (task_id, view_json) VALUES (?, ?)
                    ON CONFLICT (task_id) DO UPDATE SET view_json = excluded.view_json
                    """,
                    (task_id, response),
                )
            connection.execute(
                """
                INSERT INTO idempotency_records (task_id, idempotency_key, fingerprint, response_json)
                VALUES (?, ?, ?, ?)
                """,
                (task_id, idempotency_key, fingerprint, response),
            )
            if changes:
                _append_event(connection, task_id, operation, view)
            return view

    def get_task(self, task_id: str) -> dict:
        """Return the current view used for editorial review."""
        _require_nonblank(task_id, "task_id")
        with closing(self._connect()) as connection:
            view = _read_task(connection, task_id)
        if view is None:
            raise TaskError(404, "task_not_found")
        return view

    def get_approved_storyboard(self, task_id: str) -> dict:
        """Return the artifact and receipt of the task's current approval."""
        view = self.get_task(task_id)
        if view["state"] != "storyboard_approved":
            raise TaskError(409, "storyboard_approval_required")

        storyboard = view["storyboard"]
        referenced_ids = {source_id for beat in storyboard["beats"] for source_id in beat["source_ids"]}
        source_snapshot = sorted(
            (source for source in view["ideation"]["sources"] if source["id"] in referenced_ids),
            key=lambda source: source["id"],
        )
        return {
            "storyboard": storyboard,
            "source_snapshot": source_snapshot,
            "receipt": {
                "task_id": task_id,
                "approved_revision": view["revision"],
                "storyboard_hash": view["storyboard_hash"],
                "source_snapshot_hash": canonical_sha256(source_snapshot),
                "candidate_id": storyboard["candidate_id"],
                "hook_type": storyboard["hook_type"],
                "rubric_version": storyboard["rubric_version"],
            },
        }
