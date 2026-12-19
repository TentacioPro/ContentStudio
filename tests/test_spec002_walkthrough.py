import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.preview import resolve_preview
from contentstudio.storyboard import canonical_sha256, compile_storyboard, normalize_ideation
from contentstudio.tasks import TaskService
from scripts.spec001_render import qa
from scripts.spec002_walkthrough import run_walkthrough


ROOT = Path(__file__).resolve().parents[1]


def _expected_hashes():
    fixture = load_demo_fixture()
    ideation = normalize_ideation(fixture["ideation"])
    walkthrough = fixture["walkthrough"]
    selection = walkthrough["selection"]
    draft = fixture["starters"][selection["candidate_id"]]
    starter_close = draft["body"][-1]["text"]
    draft["body"][-1]["text"] = walkthrough["edited_close_text"]
    storyboard = compile_storyboard(ideation, selection, draft)
    referenced_ids = {source_id for beat in storyboard["beats"] for source_id in beat["source_ids"]}
    sources = sorted(
        (source for source in ideation["sources"] if source["id"] in referenced_ids),
        key=lambda source: source["id"],
    )
    return {
        "storyboard": storyboard,
        "storyboard_hash": canonical_sha256(storyboard),
        "source_snapshot_hash": canonical_sha256(sources),
        "starter_close": starter_close,
        "edited_close": walkthrough["edited_close_text"],
    }


def _run_cli(output_dir: Path, stdin_text: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "scripts.spec002_walkthrough",
            "--output-dir",
            str(output_dir),
        ],
        cwd=ROOT,
        input=stdin_text,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_walkthrough_cli_approves_renders_and_binds_exact_fixture(tmp_path):
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("walkthrough media QA uses FFmpeg and FFprobe")

    expected = _expected_hashes()
    output_dir = tmp_path / "published-demo"
    result = _run_cli(output_dir, "y\ny\n")
    assert result.returncode == 0, result.stderr

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "demo.asset.json",
        "demo.mp4",
        "demo.words.json",
    ]
    mp4 = output_dir / "demo.mp4"
    words_path = output_dir / "demo.words.json"
    asset_path = output_dir / "demo.asset.json"

    media_sha256 = hashlib.sha256(mp4.read_bytes()).hexdigest()
    asset = json.loads(asset_path.read_text(encoding="utf-8"))
    assert asset == {
        "storyboard_hash": expected["storyboard_hash"],
        "source_snapshot_hash": expected["source_snapshot_hash"],
        "media_sha256": media_sha256,
        "render_mode": "captions_only",
    }

    words = json.loads(words_path.read_text(encoding="utf-8"))
    assert len(words) == 86
    assert " ".join(item["word"] for item in words) == " ".join(
        beat["text"] for beat in expected["storyboard"]["beats"]
    )

    report = qa(mp4, words_path)
    assert (report["width"], report["height"]) == (1080, 1920)
    for key in ("duration_seconds", "video_seconds", "audio_seconds"):
        assert report[key] == pytest.approx(36, abs=1 / 24)
    assert -16.5 <= report["integrated_lufs"] <= -15.5
    assert report["caption_words"] == 86
    assert report["decoded"] is True

    stdout = result.stdout
    for expected_text in (
        "[1/5] Ideation",
        "[2/5] Hook selection (Human Gate 1)",
        "[3/5] Storyboard compilation",
        "[4/5] Storyboard approval (Human Gate 2)",
        "[5/5] Approved preview & published media",
        "One exit code beats a page of reassurance.",
        "Check the exit code before you trust the summary.",
        expected["starter_close"],
        expected["edited_close"],
        "Draft revision: 3",
        "Approved revision: 4",
        expected["storyboard_hash"],
        expected["source_snapshot_hash"],
        media_sha256,
        "Preview label: Approved preview",
        str(mp4.resolve()),
        str(words_path.resolve()),
        str(asset_path.resolve()),
    ):
        assert expected_text in stdout

    # Confirm a fresh task approving the exact same fixture binds the published MP4.
    service = TaskService(tmp_path / "verify.local.sqlite3")
    fixture = load_demo_fixture()
    selection = fixture["walkthrough"]["selection"]
    draft = fixture["starters"][selection["candidate_id"]]
    draft["body"][-1]["text"] = fixture["walkthrough"]["edited_close_text"]
    service.execute("verify", "ideation", 0, "k1", fixture["ideation"])
    service.execute("verify", "hook-selection", 1, "k2", selection)
    view = service.execute("verify", "storyboard", 2, "k3", draft)
    service.execute("verify", "storyboard-approval", 3, "k4", {"storyboard_hash": view["storyboard_hash"]})
    approved = service.get_approved_storyboard("verify")
    resolved = resolve_preview(service, "verify", mp4, asset, receipt=approved["receipt"])
    assert resolved["video_label"] == "Approved preview"
    assert resolved["binding"] == {"receipt": approved["receipt"], **asset}


@pytest.mark.parametrize("stdin_text", ["n\n", "", "\n"], ids=["decline", "eof", "blank"])
def test_walkthrough_cli_declines_at_gate_1_and_leaves_no_media(tmp_path, stdin_text):
    output_dir = tmp_path / "declined-gate-1"
    result = _run_cli(output_dir, stdin_text)
    assert result.returncode == 1
    assert not output_dir.exists()
    assert "[2/5] Hook selection (Human Gate 1)" in result.stdout
    assert "Walkthrough declined at Human Gate 1" in result.stdout
    assert "Approved preview" not in result.stdout


@pytest.mark.parametrize("stdin_text", ["y\nn\n", "y\n"], ids=["decline", "eof"])
def test_walkthrough_cli_declines_at_gate_2_and_leaves_no_media(tmp_path, stdin_text):
    expected = _expected_hashes()
    output_dir = tmp_path / "declined-gate-2"
    result = _run_cli(output_dir, stdin_text)
    assert result.returncode == 1
    assert not output_dir.exists()
    assert "[4/5] Storyboard approval (Human Gate 2)" in result.stdout
    assert f"Storyboard hash: {expected['storyboard_hash']}" in result.stdout
    assert "Walkthrough declined at Human Gate 2" in result.stdout
    assert "Approved preview" not in result.stdout


def test_walkthrough_cli_refuses_existing_output_dir(tmp_path):
    existing = tmp_path / "already-here"
    existing.mkdir()
    sentinel = existing / "keep.txt"
    sentinel.write_text("do not overwrite", encoding="utf-8")

    result = _run_cli(existing, "y\ny\n")
    assert result.returncode == 1
    assert "already exists" in result.stderr
    assert sorted(path.name for path in existing.iterdir()) == ["keep.txt"]
    assert sentinel.read_text(encoding="utf-8") == "do not overwrite"


def test_walkthrough_cleans_up_on_render_failure(tmp_path):
    output_dir = tmp_path / "failed-render"
    captured_temp_dirs: list[Path] = []

    def failing_renderer(service: TaskService, task_id: str, output: Path) -> dict:
        captured_temp_dirs.append(output.parent)
        assert (output.parent / "walkthrough.local.sqlite3").is_file()
        raise RuntimeError("simulated render failure")

    answers = iter(["y", "y"])
    with pytest.raises(RuntimeError, match="simulated render failure"):
        run_walkthrough(
            output_dir,
            input_fn=lambda _prompt="": next(answers),
            stdout=io.StringIO(),
            renderer=failing_renderer,
        )

    assert not output_dir.exists()
    assert len(captured_temp_dirs) == 1
    assert not captured_temp_dirs[0].exists()
