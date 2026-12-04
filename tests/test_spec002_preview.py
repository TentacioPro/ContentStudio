import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.tasks import TaskService


ROOT = Path(__file__).resolve().parents[1]
APPROVED_BEATS = (
    "One exit code beats a page of reassurance.",
    "The first batch in this example prints twelve passed. The summary looks reassuring, "
    "but a later check is still running.",
    "The later check fails and the full command exits with status one. Open the saved results "
    "and find the failed check. The earlier line described one batch. The exit code and results "
    "tell you how the whole run ended.",
    "Before you ship, keep three things together: the command you ran, its exit code, "
    "and the actual failing check.",
)
APPROVED_SOURCES = [
    {
        "id": "partial-run",
        "text": "In the original simulated test run, the first batch prints “12 passed” and a later check fails.",
    },
    {
        "id": "run-result",
        "text": "The simulated command exits with status 1, and the saved result identifies the failed check.",
    },
]


def canonical_digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def task_command(service, task_id, operation, revision, payload):
    return service.execute(task_id, operation, revision, f"{revision}:{operation}", payload)


def demo_draft(service, task_id, fixture, revision=0):
    view = task_command(service, task_id, "ideation", revision, fixture["ideation"])
    walkthrough = fixture["walkthrough"]
    selection = walkthrough["selection"]
    view = task_command(service, task_id, "hook-selection", view["revision"], selection)
    draft = fixture["starters"][selection["candidate_id"]]
    assert draft["body"][-1]["text"] == (
        "Save this workflow for the next time a test summary looks convincing."
    )
    draft["body"][-1]["text"] = walkthrough["edited_close_text"]
    return task_command(service, task_id, "storyboard", view["revision"], draft)


def approve(service, task_id, view):
    task_command(
        service, task_id, "storyboard-approval", view["revision"],
        {"storyboard_hash": view["storyboard_hash"]},
    )
    return service.get_approved_storyboard(task_id)


def rendered_asset(rendered_demo):
    _, output, result = rendered_demo
    assert result.returncode == 0, result.stderr
    return output, json.loads(output.with_suffix(".asset.json").read_text(encoding="utf-8"))


def run_demo(db, task_id, output):
    return subprocess.run(
        [sys.executable, "-B", "-m", "scripts.spec002_demo", "--db", str(db),
         "--task-id", task_id, "--output", str(output)],
        cwd=ROOT, check=False, capture_output=True, text=True, encoding="utf-8",
    )


@pytest.fixture(scope="module")
def rendered_demo(tmp_path_factory):
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("demo media QA uses FFmpeg and FFprobe")
    parent = tmp_path_factory.mktemp("spec002-preview")
    db = parent / "demo.local.sqlite3"
    service = TaskService(db)
    view = demo_draft(service, "demo", load_demo_fixture())
    approved = approve(service, "demo", view)
    output = parent / "demo.mp4"
    result = run_demo(db, "demo", output)
    return approved, output, result


def test_demo_cli_renders_the_explicitly_approved_story_and_records_exact_hashes(rendered_demo):
    approved, output, result = rendered_demo
    assert result.returncode == 0, result.stderr
    assert output.is_file()

    storyboard = approved["storyboard"]
    assert storyboard["script"] == "\n".join(APPROVED_BEATS)
    assert [beat["duration_hint"] for beat in storyboard["beats"]] == [3, 9, 16, 8]
    assert storyboard["angle"] == "Check the exit code before you trust the summary."
    assert (storyboard["word_count"], storyboard["duration_seconds"]) == (86, 36)
    assert approved["source_snapshot"] == APPROVED_SOURCES
    receipt = approved["receipt"]
    assert receipt == {
        "task_id": "demo",
        "approved_revision": 4,
        "candidate_id": "proof_first",
        "hook_type": "proof_first",
        "rubric_version": "hooked-v1",
        "storyboard_hash": canonical_digest(storyboard),
        "source_snapshot_hash": canonical_digest(APPROVED_SOURCES),
    }

    asset = json.loads(output.with_suffix(".asset.json").read_text(encoding="utf-8"))
    assert asset == {
        "storyboard_hash": receipt["storyboard_hash"],
        "source_snapshot_hash": receipt["source_snapshot_hash"],
        "media_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "render_mode": "captions_only",
    }
    report = json.loads(result.stdout)
    assert (report["width"], report["height"]) == (1080, 1920)
    for duration in ("duration_seconds", "video_seconds", "audio_seconds"):
        assert report[duration] == pytest.approx(36, abs=1 / 24)
    assert -16.5 <= report["integrated_lufs"] <= -15.5
    assert report["caption_words"] == 86
    assert report["decoded"] is True

    captions = json.loads(output.with_suffix(".words.json").read_text(encoding="utf-8"))
    previous_end = 0
    for text, start, end in zip(APPROVED_BEATS, (0, 3, 12, 28), (3, 12, 28, 36)):
        words = [word for word in captions if start <= word["start"] < end]
        assert " ".join(word["word"] for word in words) == text
        for word in words:
            assert max(start, previous_end) <= word["start"] < word["end"] <= end
            previous_end = word["end"]

    samples = []
    for second in (0.75, 12.5, 28.5):
        frame = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(output), "-frames:v", "1",
             "-vf", "scale=216:384", "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads:v", "1", "pipe:1"],
            check=True, capture_output=True,
        ).stdout
        assert len(frame) == 216 * 384 * 3
        pixels = list(zip(frame[::3], frame[1::3], frame[2::3]))
        assert sum(r >= 185 and g >= 170 and g - b >= 45 for r, g, b in pixels) > 10
        assert sum(min(rgb) >= 208 and max(rgb) - min(rgb) <= 18 for rgb in pixels) > 20
        samples.append(frame)
    assert len(set(samples)) == 3


def test_two_independently_approved_tasks_bind_the_same_asset_to_distinct_receipts(tmp_path, rendered_demo):
    from contentstudio.preview import resolve_preview

    output, asset = rendered_asset(rendered_demo)
    service = TaskService(tmp_path / "tasks.local.sqlite3")
    for task_id in ("first", "second"):
        view = demo_draft(service, task_id, load_demo_fixture())
        approved = approve(service, task_id, view)
        resolved = resolve_preview(service, task_id, output, asset)

        assert resolved == {
            "storyboard": approved["storyboard"],
            "video_label": "Approved preview",
            "binding": {"receipt": approved["receipt"], **asset},
        }
        assert resolved["binding"]["receipt"]["task_id"] == task_id

    other_receipt = service.get_approved_storyboard("first")["receipt"]
    resolved = resolve_preview(service, "second", output, asset, receipt=other_receipt)
    assert resolved["binding"] is None
    assert resolved["video_label"] == "Sample video"


@pytest.mark.parametrize("invalid_asset", ["changed_bytes", "missing_file", "wrong_mode", "non_object"])
def test_binder_requires_the_recorded_media_bytes_and_render_mode(tmp_path, rendered_demo, invalid_asset):
    from contentstudio.preview import resolve_preview

    output, asset = rendered_asset(rendered_demo)
    service = TaskService(tmp_path / "tasks.local.sqlite3")
    view = demo_draft(service, "demo", load_demo_fixture())
    approved = approve(service, "demo", view)

    if invalid_asset == "changed_bytes":
        replacement = tmp_path / "replacement.mp4"
        replacement.write_bytes(output.read_bytes() + b"changed")
        output = replacement
    elif invalid_asset == "missing_file":
        output = tmp_path / "missing.mp4"
    elif invalid_asset == "wrong_mode":
        asset["render_mode"] = "narration"
    else:
        asset = []

    assert resolve_preview(service, "demo", output, asset) == {
        "storyboard": approved["storyboard"], "video_label": None, "binding": None,
    }


def test_only_the_current_approval_with_both_matching_hashes_can_bind(tmp_path, rendered_demo):
    from contentstudio.preview import resolve_preview

    output, asset = rendered_asset(rendered_demo)
    service = TaskService(tmp_path / "tasks.local.sqlite3")
    view = demo_draft(service, "demo", load_demo_fixture())
    original_receipt = approve(service, "demo", view)["receipt"]

    fixture = load_demo_fixture()
    draft = fixture["starters"]["proof_first"]
    draft["body"][-1]["text"] = "Before you ship, record the command, its exit code, and the failing check."
    view = task_command(service, "demo", "storyboard", original_receipt["approved_revision"], draft)
    assert resolve_preview(service, "demo", output, asset) == {
        "storyboard": view["storyboard"], "video_label": "Sample video", "binding": None,
    }
    beat_edit = approve(service, "demo", view)
    assert beat_edit["receipt"]["source_snapshot_hash"] == asset["source_snapshot_hash"]
    assert beat_edit["receipt"]["storyboard_hash"] != asset["storyboard_hash"]
    assert resolve_preview(service, "demo", output, asset) == {
        "storyboard": beat_edit["storyboard"], "video_label": "Sample video", "binding": None,
    }

    fixture = load_demo_fixture()
    fixture["ideation"]["sources"][0]["text"] = "The first batch passes before a later check fails."
    view = demo_draft(service, "demo", fixture, beat_edit["receipt"]["approved_revision"])
    source_edit = approve(service, "demo", view)
    assert source_edit["receipt"]["storyboard_hash"] == asset["storyboard_hash"]
    assert source_edit["receipt"]["source_snapshot_hash"] != asset["source_snapshot_hash"]
    assert resolve_preview(service, "demo", output, asset) == {
        "storyboard": source_edit["storyboard"], "video_label": "Sample video", "binding": None,
    }

    view = demo_draft(service, "demo", load_demo_fixture(), source_edit["receipt"]["approved_revision"])
    restored = approve(service, "demo", view)
    assert restored["receipt"]["approved_revision"] > original_receipt["approved_revision"]
    assert resolve_preview(service, "demo", output, asset, receipt=original_receipt) == {
        "storyboard": restored["storyboard"], "video_label": "Sample video", "binding": None,
    }
    current = resolve_preview(service, "demo", output, asset, receipt=restored["receipt"])
    assert current["video_label"] == "Approved preview"
    assert current["binding"] == {"receipt": restored["receipt"], **asset}


@pytest.mark.parametrize("changed_hash", ["storyboard_hash", "source_snapshot_hash"])
def test_relabeling_demo_sidecar_cannot_bind_original_clip_to_edited_content(
    tmp_path, rendered_demo, changed_hash,
):
    from contentstudio.preview import resolve_preview

    output, asset = rendered_asset(rendered_demo)
    service = TaskService(tmp_path / "tasks.local.sqlite3")
    fixture = load_demo_fixture()
    if changed_hash == "storyboard_hash":
        fixture["walkthrough"]["edited_close_text"] = (
            "Before you ship, record the command, its exit code, and the failing check."
        )
    else:
        fixture["ideation"]["sources"][0]["text"] = (
            "The first batch passes before a later check fails."
        )
    view = demo_draft(service, "edited", fixture)
    approved = approve(service, "edited", view)
    receipt = approved["receipt"]
    assert {
        key for key in ("storyboard_hash", "source_snapshot_hash") if asset[key] != receipt[key]
    } == {changed_hash}

    relabeled_asset = {**asset, changed_hash: receipt[changed_hash]}
    assert resolve_preview(service, "edited", output, relabeled_asset) == {
        "storyboard": approved["storyboard"],
        "video_label": "Sample video",
        "binding": None,
    }


@pytest.mark.parametrize("changed_and_approved", [False, True], ids=["unapproved_draft", "approved_edit"])
def test_demo_cli_requires_current_approval_of_the_exact_fixture(tmp_path, changed_and_approved):
    db = tmp_path / "demo.local.sqlite3"
    service = TaskService(db)
    fixture = load_demo_fixture()
    if changed_and_approved:
        fixture["walkthrough"]["edited_close_text"] = (
            "Before you ship, record the command, its exit code, and the failing check."
        )
    view = demo_draft(service, "demo", fixture)
    if changed_and_approved:
        approve(service, "demo", view)

    before = service.get_task("demo")
    output = tmp_path / "renders" / "demo.mp4"
    result = run_demo(db, "demo", output)
    assert result.returncode == 1, result.stderr
    if changed_and_approved:
        assert "Approve the exact SPEC-002 demo storyboard and sources first" in result.stderr
    else:
        assert "storyboard_approval_required" in result.stderr
    assert service.get_task("demo") == before
    assert not output.parent.exists()
