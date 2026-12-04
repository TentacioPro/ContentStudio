import json
from pathlib import Path

import pytest

from scripts.codex_evidence import build_timeline, parse_codex_rollout, sanitize_text


PROJECTLESS = r"C:\Users\example\Documents\Codex\2026-12-03\files-pasted-by-the-user-codex"
PROJECT = r"D:\ContentStudio"
WORKTREE = r"d:/contentstudio-WT/worker"
RECEIPT = {"chunk_id": "abcd", "wall_time_seconds": 1.0, "exit_code": 0, "output": "private stdout"}


def _write_rollout(path, cwd, *payloads):
    events = [
        {"timestamp": "2026-12-04T10:00:00Z", "type": "session_meta", "payload": {"id": "sess-1", "cwd": cwd}},
        {"timestamp": "2026-12-04T10:01:00Z", "type": "turn_context", "payload": {"cwd": cwd, "model": "gpt-6.2-sol", "effort": "high"}},
        {"timestamp": "2026-12-04T10:02:00Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": "private prompt token=mysecret123"}},
        *({"timestamp": "2026-12-04T10:03:00Z", "type": "response_item", "payload": payload} for payload in payloads),
        {"timestamp": "2026-12-04T10:05:00Z", "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 1200, "cached_input_tokens": 300, "output_tokens": 250}}}},
    ]
    path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")


def _shell_arguments(workdir):
    args = {"cmd": "private command", "login": False}
    if workdir is not None:
        args["workdir"] = workdir
    return args


def _desktop_shell(workdir):
    args = ", ".join(f"{key}: {json.dumps(value)}" for key, value in _shell_arguments(workdir).items())
    return f"tools.exec_command({{{args}}})"


def _desktop_call(source, call_id="call-1"):
    return {"type": "custom_tool_call", "name": "exec", "call_id": call_id, "input": source}


def _desktop_output(*blocks, call_id="call-1"):
    return {
        "type": "custom_tool_call_output",
        "call_id": call_id,
        "output": [
            {"type": "input_text", "text": "Script completed\nWall time: 1.0 seconds\nOutput:"},
            *({"type": "input_text", "text": json.dumps(value) if isinstance(value, dict) else value} for value in blocks),
        ],
    }


def _cli_call(workdir):
    return {
        "type": "function_call", "name": "exec_command", "call_id": "call-1",
        "arguments": json.dumps(_shell_arguments(workdir)),
    }


def _cli_output():
    return {
        "type": "function_call_output", "call_id": "call-1",
        "output": "Chunk ID: abcd\nWall time: 1.0 seconds\nProcess exited with code 1\nOutput:\nprivate stdout\n",
    }


def test_sanitize_redacts_api_keys():
    raw = "use key sk-abcdef1234567890abcdef and password=supersecretvalue"
    cleaned = sanitize_text(raw)
    assert "sk-abcdef" not in cleaned
    assert "supersecretvalue" not in cleaned
    assert "[redacted-key]" in cleaned
    assert "[redacted-secret]" in cleaned


def test_build_timeline_extracts_models_effort_and_tokens(tmp_path: Path):
    sessions_dir = tmp_path / "sessions"
    sessions_dir.mkdir()
    _write_rollout(sessions_dir / "rollout-test.jsonl", PROJECT, _cli_call(None), _cli_output())

    timeline = build_timeline(tmp_path, sessions_dir)
    assert timeline["summary"]["session_count"] == 1
    assert timeline["summary"]["models"] == {"gpt-6.2-sol": 1}
    assert timeline["summary"]["efforts"] == {"high": 1}
    sess = timeline["sessions"][0]
    assert sess["active_minutes"] == 5
    assert sess["tokens"] == {"input": 1200, "cached_input": 300, "output": 250}
    assert sess["tool_calls"] == 1


@pytest.mark.parametrize(
    "payloads",
    [
        (_desktop_call(f"text(await {_desktop_shell(WORKTREE)});"), _desktop_output(RECEIPT)),
        (
            _desktop_call(f"// @exec: {{\"yield_time_ms\": 1000}}\nconst result = await {_desktop_shell(PROJECT)};\ntext(result);"),
            _desktop_output({**RECEIPT, "exit_code": None, "session_id": 4491}),
        ),
        (_cli_call(PROJECT), _cli_output()),
    ],
    ids=["desktop-direct", "desktop-running", "cli"],
)
def test_projectless_session_exports_only_safe_evidence(tmp_path, payloads):
    rollout = tmp_path / "rollout-test.jsonl"
    _write_rollout(rollout, PROJECTLESS, *payloads)
    session = parse_codex_rollout(rollout, project_filter="CONTENTSTUDIO")

    assert session is not None
    assert session["session_id"] == "sess-1"
    assert session["cwd"] == "ContentStudio"
    assert session["prompts_preview"] == []
    exported = json.dumps(session)
    for private_text in (PROJECTLESS, "private prompt", "private command", "private stdout", "mysecret123"):
        assert private_text not in exported


@pytest.mark.parametrize(
    "workdir",
    [r"D:\ContentStudio-backup", r"D:\Other\ContentStudio", r"E:\ContentStudio", r"D:ContentStudio", r"D:\ContentStudio\..\Other"],
)
def test_contentstudio_rejects_shell_working_directory_outside_roots(tmp_path, workdir):
    rollout = tmp_path / "rollout-test.jsonl"
    _write_rollout(rollout, workdir, _cli_call(workdir), _cli_output())
    assert parse_codex_rollout(rollout) is None


@pytest.mark.parametrize(
    "cwd,payloads",
    [
        (PROJECT, ()),
        (PROJECT, (_cli_call(PROJECTLESS), _cli_output())),
        (PROJECTLESS, ({"type": "message", "role": "user", "content": f"Work in {PROJECT}"},)),
        (PROJECTLESS, ({"type": "message", "role": "developer", "content": f"writable_roots: {PROJECT}"},)),
        (PROJECTLESS, (_desktop_call(f"text(await {_desktop_shell(PROJECT)});"),)),
        (PROJECTLESS, (_desktop_call(f"text(await {_desktop_shell(PROJECT)});"), _desktop_output(RECEIPT, call_id="different"))),
        (PROJECTLESS, (_desktop_call(f"text(await {_desktop_shell(PROJECT)});"), _desktop_output("exec command rejected by user"))),
        (PROJECTLESS, (_desktop_call(f"if (false) text(await {_desktop_shell(PROJECT)});\ntext({json.dumps(RECEIPT)});"), _desktop_output(RECEIPT))),
        (PROJECTLESS, (_desktop_call(f"const result = await {_desktop_shell(PROJECT)}; text({json.dumps(RECEIPT)});"), _desktop_output(RECEIPT))),
        (PROJECTLESS, (_desktop_call(f"const result = await Promise.allSettled([{_desktop_shell(PROJECT)}, {_desktop_shell(PROJECTLESS)}]); text(result[1]);"), _desktop_output({"status": "fulfilled", "value": RECEIPT}))),
        (PROJECTLESS, (_cli_call(PROJECT), {"type": "function_call_output", "call_id": "call-1", "output": "Rejected.\nProcess exited with code 0\nOutput:"})),
        (PROJECTLESS, (_desktop_call(f"text(await {_desktop_shell(PROJECT)});"), _desktop_output('{"error": "denied", "exit_code": 0}'))),
        (
            PROJECT,
            (
                _desktop_call('text(await tools.exec_command({cmd: "private command", max_output_tokens: 001}));'),
                _desktop_output(RECEIPT),
            ),
        ),
        (
            PROJECTLESS,
            (
                _cli_call(None) | {"arguments": json.dumps({"cmd": f"Write-Output '{PROJECT}'"})},
                _cli_output(),
            ),
        ),
    ],
    ids=[
        "cwd-only", "overridden-project-cwd", "user-mention", "permission-roots", "missing-receipt", "different-call",
        "denied", "unexecuted-wrapper", "unrelated-wrapper-result", "ambiguous-wrapper", "fake-cli-receipt", "fake-desktop-receipt",
        "malformed-options", "command-text-only",
    ],
)
def test_contentstudio_requires_corroborated_shell_execution(tmp_path, cwd, payloads):
    rollout = tmp_path / "rollout-test.jsonl"
    _write_rollout(rollout, cwd, *payloads)
    assert parse_codex_rollout(rollout) is None


def test_custom_project_filter_still_matches_session_cwd(tmp_path):
    rollout = tmp_path / "rollout-test.jsonl"
    _write_rollout(rollout, r"C:\src\OtherProject")

    session = parse_codex_rollout(rollout, project_filter="otherproject")
    assert session["cwd"] == r"C:\src\OtherProject"
    assert session["prompts_preview"] == ["private prompt [redacted-secret]"]
