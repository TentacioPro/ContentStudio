import json
from pathlib import Path

from scripts.codex_evidence import build_timeline, sanitize_text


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
    rollout = sessions_dir / "rollout-test.jsonl"
    events = [
        {"timestamp": "2026-11-26T10:00:00Z", "type": "session_meta", "payload": {"id": "sess-1", "cwd": "D:\\ContentStudio"}},
        {"timestamp": "2026-11-26T10:01:00Z", "type": "turn_context", "payload": {"model": "gpt-6.2-sol", "effort": "high"}},
        {"timestamp": "2026-11-26T10:02:00Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": "Build SPEC-001 with token=mysecret123"}},
        {"timestamp": "2026-11-26T10:05:00Z", "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 1200, "cached_input_tokens": 300, "output_tokens": 250}}}},
    ]
    rollout.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    timeline = build_timeline(tmp_path, sessions_dir, project_filter="contentstudio")
    assert timeline["summary"]["session_count"] == 1
    assert timeline["summary"]["models"] == {"gpt-6.2-sol": 1}
    assert timeline["summary"]["efforts"] == {"high": 1}
    sess = timeline["sessions"][0]
    assert sess["active_minutes"] == 5
    assert sess["tokens"] == {"input": 1200, "cached_input": 300, "output": 250}
    assert "mysecret123" not in sess["prompts_preview"][0]
