"""Resolve a local captions-only asset against a task's current approval."""

import hashlib
from pathlib import Path
import re

from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.storyboard import canonical_sha256, compile_storyboard, normalize_ideation
from contentstudio.tasks import TaskError, TaskService


def is_approved_demo(approved: dict) -> bool:
    """Check the approved artifact and receipt against the cleared demo fixture."""
    fixture = load_demo_fixture()
    ideation = normalize_ideation(fixture["ideation"])
    walkthrough = fixture["walkthrough"]
    selection = walkthrough["selection"]
    draft = fixture["starters"][selection["candidate_id"]]
    draft["body"][-1]["text"] = walkthrough["edited_close_text"]
    storyboard = compile_storyboard(ideation, selection, draft)
    referenced_ids = {source_id for beat in storyboard["beats"] for source_id in beat["source_ids"]}
    sources = sorted(
        (source for source in ideation["sources"] if source["id"] in referenced_ids),
        key=lambda source: source["id"],
    )
    receipt = approved["receipt"]
    return (
        approved["storyboard"] == storyboard
        and approved["source_snapshot"] == sources
        and receipt["storyboard_hash"] == canonical_sha256(storyboard)
        and receipt["source_snapshot_hash"] == canonical_sha256(sources)
    )


def _verified_media(metadata: dict, media_path: Path) -> bool:
    if metadata.get("render_mode") != "captions_only":
        return False
    for key in ("storyboard_hash", "source_snapshot_hash", "media_sha256"):
        digest = metadata.get(key)
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            return False
    try:
        with media_path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError:
        return False
    return digest == metadata.get("media_sha256")


def resolve_preview(
    service: TaskService,
    task_id: str,
    media_path: Path | None = None,
    metadata: object = None,
    *,
    receipt: dict | None = None,
) -> dict:
    """Return beat preview, a label for verified media, and the current binding if matched.

    Supply ``receipt`` when acting on a previously read approval. A stale
    receipt leaves the clip eligible only as a sample.
    """
    asset = metadata if isinstance(metadata, dict) else {}
    has_media = media_path is not None and _verified_media(asset, media_path)
    try:
        approved = service.get_approved_storyboard(task_id)
    except TaskError as error:
        if error.code != "storyboard_approval_required":
            raise
        approved = None
        storyboard = service.get_task(task_id)["storyboard"]
    else:
        storyboard = approved["storyboard"]

    preview = {"storyboard": storyboard, "video_label": None, "binding": None}
    if not has_media:
        return preview

    preview["video_label"] = "Sample video"
    if approved is None:
        return preview
    current = approved["receipt"]
    if receipt is not None and receipt != current:
        return preview
    if (
        asset["storyboard_hash"] == current["storyboard_hash"]
        and asset["source_snapshot_hash"] == current["source_snapshot_hash"]
        and is_approved_demo(approved)
    ):
        preview["video_label"] = "Approved preview"
        preview["binding"] = {
            "receipt": current,
            "storyboard_hash": current["storyboard_hash"],
            "source_snapshot_hash": current["source_snapshot_hash"],
            "media_sha256": asset["media_sha256"],
            "render_mode": asset["render_mode"],
        }
    return preview
