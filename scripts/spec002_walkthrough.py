"""Interactive SPEC-002 judge walkthrough over local loopback HTTP and FFmpeg."""

import argparse
from contextlib import contextmanager
from copy import deepcopy
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import socket
import sys
from tempfile import TemporaryDirectory
import threading
import time

import uvicorn

from contentstudio.api import create_app
from contentstudio.demo_fixture import load_demo_fixture
from contentstudio.preview import resolve_preview
from contentstudio.tasks import TaskError, TaskService
from scripts.spec002_demo import render_demo

TASK_ID = "demo"


@contextmanager
def serve_loopback(database: Path):
    """Serve the local task API on an ephemeral loopback port."""
    config = uvicorn.Config(
        create_app(database),
        loop="asyncio",
        ws="none",
        log_level="critical",
    )
    server = uvicorn.Server(config)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        host, port = listener.getsockname()
        thread = threading.Thread(
            target=server.run,
            kwargs={"sockets": [listener]},
            daemon=True,
        )
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while thread.is_alive() and not server.started and time.monotonic() < deadline:
                time.sleep(0.01)
            if not server.started:
                raise RuntimeError("The loopback HTTP server did not start")
            yield host, port
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("The loopback HTTP server did not stop cleanly")


def _http_json(
    address: tuple[str, int],
    method: str,
    path: str,
    body: dict | None = None,
    idempotency_key: str | None = None,
) -> dict:
    connection = HTTPConnection(*address, timeout=10)
    try:
        connection.putrequest(method, path)
        encoded = None
        if body is not None:
            encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
            connection.putheader("Content-Type", "application/json")
            connection.putheader("Content-Length", str(len(encoded)))
        if idempotency_key is not None:
            connection.putheader("Idempotency-Key", idempotency_key)
        connection.endheaders(encoded)
        response = connection.getresponse()
        payload = json.loads(response.read().decode("utf-8"))
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} on {method} {path}: {payload}")
        return payload
    finally:
        connection.close()


def _confirm(prompt: str, input_fn, out) -> bool:
    print(prompt, end="", flush=True, file=out)
    try:
        answer = input_fn("")
    except (EOFError, KeyboardInterrupt):
        print("", file=out)
        return False
    return answer.strip().lower() in {"y", "yes"}


def _verify_approved_preview(
    service: TaskService,
    task_id: str,
    media_path: Path,
    asset: dict,
    receipt: dict,
) -> dict:
    preview = resolve_preview(service, task_id, media_path, asset, receipt=receipt)
    binding = preview.get("binding")
    if (
        preview.get("video_label") != "Approved preview"
        or not isinstance(binding, dict)
        or binding.get("receipt") != receipt
        or binding.get("storyboard_hash") != receipt["storyboard_hash"]
        or binding.get("source_snapshot_hash") != receipt["source_snapshot_hash"]
        or binding.get("media_sha256") != asset.get("media_sha256")
        or binding.get("render_mode") != "captions_only"
    ):
        raise RuntimeError(
            f"Rendered media failed Approved preview binding: label={preview.get('video_label')!r}"
        )
    return preview


def _publish_artifacts(staged_mp4: Path, output_dir: Path) -> dict[str, Path]:
    files = {
        "mp4": (staged_mp4, output_dir / "demo.mp4"),
        "words": (staged_mp4.with_suffix(".words.json"), output_dir / "demo.words.json"),
        "asset": (staged_mp4.with_suffix(".asset.json"), output_dir / "demo.asset.json"),
    }
    output_dir.mkdir(parents=True, exist_ok=False)
    try:
        for src, dst in files.values():
            shutil.copy2(src, dst)
    except Exception:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise
    return {key: dst for key, (_, dst) in files.items()}


def run_walkthrough(
    output_dir: Path,
    *,
    input_fn=input,
    stdout=None,
    renderer=render_demo,
) -> dict | None:
    """Run the SPEC-002 fixture walkthrough through both human gates and publish media."""
    out = sys.stdout if stdout is None else stdout
    target_dir = output_dir.resolve()
    if target_dir.exists():
        raise FileExistsError(f"Output directory already exists: {target_dir}")

    fixture = load_demo_fixture()
    selection = fixture["walkthrough"]["selection"]
    edited_close = fixture["walkthrough"]["edited_close_text"]

    with TemporaryDirectory(prefix="spec002-walkthrough.local.") as tmp:
        tmp_path = Path(tmp)
        db_path = tmp_path / "walkthrough.local.sqlite3"
        if db_path.exists():
            raise RuntimeError(f"Temporary database already exists: {db_path}")

        with serve_loopback(db_path) as address:
            # Stage 1: Fixture ideation over loopback HTTP
            created = _http_json(
                address,
                "PUT",
                f"/tasks/{TASK_ID}/ideation",
                {"expected_revision": 0, **fixture["ideation"]},
                "walkthrough-ideation",
            )
            scores = {item["candidate_id"]: item["score"] for item in created["rubric_scores"]}
            chosen = next(
                candidate
                for candidate in created["ideation"]["candidates"]
                if candidate["id"] == selection["candidate_id"]
            )

            print("[1/5] Ideation", file=out)
            print(f"  Topic: {created['ideation']['topic']}", file=out)
            print(f"  Revision: {created['revision']} ({created['state']})", file=out)
            for source in created["ideation"]["sources"]:
                print(f"  Source [{source['id']}]: {source['text']}", file=out)
            for candidate in created["ideation"]["candidates"]:
                print(
                    f"  Hook [{candidate['id']}] ({candidate['hook_type']}, "
                    f"score={scores[candidate['id']]}/4, sources={candidate['source_ids']}): "
                    f"{candidate['text']}",
                    file=out,
                )

            # Stage 2: Human Gate 1 - confirm sourced hook and angle
            print("\n[2/5] Hook selection (Human Gate 1)", file=out)
            print(
                f"  Sample hook: [{chosen['id']}] ({chosen['hook_type']}) "
                f"{chosen['text']} (sources: {', '.join(chosen['source_ids'])})",
                file=out,
            )
            print(f"  Angle: {selection['angle']}", file=out)
            if not _confirm("Confirm this sourced hook and angle? [y/N]: ", input_fn, out):
                print("Walkthrough declined at Human Gate 1. No media published.", file=out)
                return None

            selected = _http_json(
                address,
                "POST",
                f"/tasks/{TASK_ID}/hook-selection",
                {"expected_revision": created["revision"], **selection},
                "walkthrough-hook-selection",
            )

            # Stage 3: Compile exact storyboard with authored closing edit
            draft_input = deepcopy(fixture["starters"][selection["candidate_id"]])
            starter_close = draft_input["body"][-1]["text"]
            draft_input["body"][-1]["text"] = edited_close
            _http_json(
                address,
                "PUT",
                f"/tasks/{TASK_ID}/storyboard",
                {"expected_revision": selected["revision"], **draft_input},
                "walkthrough-storyboard",
            )
            draft_view = _http_json(address, "GET", f"/tasks/{TASK_ID}")
            storyboard = draft_view["storyboard"]

            print("\n[3/5] Storyboard compilation", file=out)
            print(f"  Closing edit (starter): {starter_close}", file=out)
            print(f"  Closing edit (authored): {edited_close}", file=out)
            print(
                f"  Totals: {storyboard['duration_seconds']}s, {storyboard['word_count']} words",
                file=out,
            )
            for index, beat in enumerate(storyboard["beats"], start=1):
                sources = ", ".join(beat["source_ids"]) if beat["source_ids"] else "none"
                print(
                    f"  Beat {index} [{beat['phase']}, {beat['duration_hint']}s, sources={sources}]: "
                    f"{beat['text']} (visual: {beat['visual_cue']})",
                    file=out,
                )

            # Stage 4: Human Gate 2 - confirm exact revision and storyboard hash
            print("\n[4/5] Storyboard approval (Human Gate 2)", file=out)
            print(f"  Draft revision: {draft_view['revision']}", file=out)
            print(f"  Storyboard hash: {draft_view['storyboard_hash']}", file=out)
            if not _confirm(
                f"Approve revision {draft_view['revision']} "
                f"(hash {draft_view['storyboard_hash']})? [y/N]: ",
                input_fn,
                out,
            ):
                print("Walkthrough declined at Human Gate 2. No media published.", file=out)
                return None

            _http_json(
                address,
                "POST",
                f"/tasks/{TASK_ID}/storyboard-approval",
                {
                    "expected_revision": draft_view["revision"],
                    "storyboard_hash": draft_view["storyboard_hash"],
                },
                "walkthrough-storyboard-approval",
            )
            approved = _http_json(address, "GET", f"/tasks/{TASK_ID}/approved-storyboard")

        # Stage 5: Render and bind Approved preview, then publish
        receipt = approved["receipt"]
        service = TaskService(db_path)
        staged_mp4 = tmp_path / "demo.mp4"
        report = renderer(service, TASK_ID, staged_mp4)
        asset = json.loads(staged_mp4.with_suffix(".asset.json").read_text(encoding="utf-8"))
        _verify_approved_preview(service, TASK_ID, staged_mp4, asset, receipt)

        published = _publish_artifacts(staged_mp4, target_dir)
        try:
            preview = _verify_approved_preview(service, TASK_ID, published["mp4"], asset, receipt)
        except Exception:
            shutil.rmtree(target_dir, ignore_errors=True)
            raise

        binding = preview["binding"]
        print("\n[5/5] Approved preview & published media", file=out)
        print(f"  Preview label: {preview['video_label']}", file=out)
        print(f"  Task ID: {receipt['task_id']}", file=out)
        print(f"  Approved revision: {receipt['approved_revision']}", file=out)
        print(f"  Storyboard hash: {binding['storyboard_hash']}", file=out)
        print(f"  Source snapshot hash: {binding['source_snapshot_hash']}", file=out)
        print(f"  Media SHA-256: {binding['media_sha256']}", file=out)
        print(f"  Render mode: {binding['render_mode']}", file=out)
        print(f"  MP4: {published['mp4']}", file=out)
        print(f"  Captions: {published['words']}", file=out)
        print(f"  Asset metadata: {published['asset']}", file=out)

        return {
            "approved": approved,
            "preview": preview,
            "report": report,
            "paths": {key: str(path) for key, path in published.items()},
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="New directory where the approved demo MP4 and sidecars will be written.",
    )
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        result = run_walkthrough(args.output_dir)
    except (TaskError, ValueError, FileExistsError, OSError, RuntimeError) as error:
        print(f"SPEC-002 walkthrough: {error}", file=sys.stderr)
        return 1
    return 0 if result is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
