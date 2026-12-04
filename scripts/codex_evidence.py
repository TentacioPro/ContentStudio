"""Read-only Codex Evidence Pack exporter for ContentStudio.

Scans local Codex rollout logs (~/.codex/sessions) matching this repository
and combines them with local Git commit history into sanitized:
  - docs/codex-evidence/TIMELINE.json
  - docs/codex-evidence/TIMELINE.md

Never modifies ~/.codex/sessions and redacts secret/token patterns before writing.
"""
from __future__ import annotations

import argparse
import json
import ntpath
import re
import subprocess
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path, PureWindowsPath

GAP_MINUTES = 20

SECRET_REDACT_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[redacted-key]"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[redacted-aws]"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "[redacted-gh]"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"), "[redacted-slack]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL), "[redacted-pem]"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\s*[=:]\s*\S{6,}"), "[redacted-secret]"),
]

BOILERPLATE_PREFIXES = (
    "# AGENTS.md",
    "<environment_context>",
    "<INSTRUCTIONS>",
    "<permissions",
    "<user_instructions>",
    "The following is a <SYSTEM_MESSAGE>",
)


def sanitize_text(text: str) -> str:
    cleaned = text
    for pat, repl in SECRET_REDACT_PATTERNS:
        cleaned = pat.sub(repl, cleaned)
    return cleaned


def parse_iso_local(ts: str | None) -> datetime | None:
    if not ts or not isinstance(ts, str):
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.astimezone()
    return dt.astimezone()


def _extract_content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return ""


# Desktop exec can run arbitrary JavaScript. Recognize only a direct shell call
# whose unmodified result is emitted, with a literal options object.
_JS_STRING = r'"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"'
_JS_LITERAL = rf'(?:{_JS_STRING}|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?|true|false|null|\[\s*(?:{_JS_STRING}(?:\s*,\s*{_JS_STRING})*)?\s*\])'
_JS_PROPERTY = rf"(?P<key>[A-Za-z_]\w*)\s*:\s*(?P<value>{_JS_LITERAL})"
_JS_FIELD = rf"[A-Za-z_]\w*\s*:\s*{_JS_LITERAL}"
_JS_OPTIONS = rf"\{{\s*(?P<options>{_JS_FIELD}(?:\s*,\s*{_JS_FIELD})*)\s*,?\s*\}}"
_DESKTOP_EXEC = rf"tools\.exec_command\s*\(\s*{_JS_OPTIONS}\s*\)"
_DESKTOP_CALLS = (
    re.compile(rf"text\s*\(\s*await\s+{_DESKTOP_EXEC}\s*\)\s*;?"),
    re.compile(rf"(?:const|let)\s+(?P<result>[A-Za-z_$][\w$]*)\s*=\s*await\s+{_DESKTOP_EXEC}\s*;\s*text\s*\(\s*(?P=result)\s*\)\s*;?"),
)
_CLI_RECEIPT = re.compile(
    r"Chunk ID: [0-9a-fA-F]+\r?\nWall time: [0-9.]+ seconds\r?\n"
    r"(?:Process exited with code -?\d+|Process running with session ID \d+)(?:\r?\n|$)"
)


def _json_object(text: object) -> dict:
    if isinstance(text, str):
        try:
            result = json.loads(text)
        except ValueError:
            return {}
        if isinstance(result, dict):
            return result
    return {}


def _contentstudio_workdir(path: object) -> bool:
    if not isinstance(path, str) or not re.match(r"^d:[\\/]", path, re.IGNORECASE):
        return False
    # Avoid forms Win32 may reinterpret when opening a directory.
    if any(component.endswith((" ", ".")) and component not in (".", "..") for component in re.split(r"[\\/]", path)):
        return False
    parts = PureWindowsPath(ntpath.normpath(path)).parts
    return len(parts) >= 2 and parts[1].casefold() in ("contentstudio", "contentstudio-wt")


def _desktop_shell_options(source: object) -> dict:
    if not isinstance(source, str):
        return {}
    source = re.sub(r"\A// @exec:[^\r\n]*\r?\n", "", source.strip()).strip()
    for pattern in _DESKTOP_CALLS:
        match = pattern.fullmatch(source)
        if match:
            options = {}
            for prop in re.finditer(_JS_PROPERTY, match["options"]):
                key = prop["key"]
                if key in options:
                    return {}
                try:
                    options[key] = json.loads(prop["value"])
                except ValueError:
                    return {}
            return options
    return {}


def _project_shell_call(payload: dict, cwd: str) -> str:
    call = payload.get("type"), payload.get("name")
    if call == ("function_call", "exec_command"):
        options = _json_object(payload.get("arguments"))
        output_type = "function_call_output"
    elif call == ("custom_tool_call", "exec"):
        options = _desktop_shell_options(payload.get("input"))
        output_type = "custom_tool_call_output"
    else:
        return ""
    command = options.get("cmd")
    if isinstance(command, str) and command.strip() and _contentstudio_workdir(options.get("workdir", cwd)):
        return output_type
    return ""


def _shell_execution_receipt(payload: dict) -> bool:
    output = payload.get("output")
    if payload.get("type") == "function_call_output":
        return bool(_CLI_RECEIPT.match(_extract_content_text(output).lstrip()))
    # Desktop emits the script status and the result of text(...) as separate
    # blocks. Shell stdout remains nested in the result and is never matched.
    if not isinstance(output, list) or len(output) != 2:
        return False
    header, result = output
    if not (
        isinstance(header, dict)
        and header.get("type") == "input_text"
        and isinstance(header.get("text"), str)
        and header["text"].startswith("Script completed\n")
        and isinstance(result, dict)
        and result.get("type") == "input_text"
    ):
        return False
    receipt = _json_object(result.get("text"))
    return (
        isinstance(receipt.get("wall_time_seconds"), (int, float))
        and isinstance(receipt.get("output"), str)
        and not any(key in receipt for key in ("error", "isError", "is_error"))
        and (type(receipt.get("exit_code")) is int or type(receipt.get("session_id")) is int)
    )


def parse_codex_rollout(path: Path, project_filter: str = "contentstudio") -> dict | None:
    """Parse one Codex .jsonl rollout file safely."""
    session_id = path.stem
    cwd_raw = ""
    turn_cwd = ""
    contentstudio = project_filter.casefold() == "contentstudio"
    project_worked = False
    project_calls: dict[str, str] = {}
    models: Counter[str] = Counter()
    efforts: Counter[str] = Counter()
    timestamps: list[datetime] = []
    prompts: list[str] = []
    tok_in = tok_cache = tok_out = 0
    prev_in = prev_cache = prev_out = 0
    tool_calls = 0

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue

        otype = obj.get("type")
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        dt = parse_iso_local(obj.get("timestamp"))

        if otype == "session_meta":
            if payload.get("id"):
                session_id = str(payload["id"])
            if payload.get("cwd"):
                cwd_raw = str(payload["cwd"])
            if payload.get("model"):
                models[str(payload["model"])] += 1
            if dt:
                timestamps.append(dt)
        elif otype == "turn_context":
            if isinstance(payload.get("cwd"), str) and payload["cwd"]:
                turn_cwd = payload["cwd"]
                if not cwd_raw:
                    cwd_raw = turn_cwd
            if payload.get("model"):
                models[str(payload["model"])] += 1
            if payload.get("effort"):
                efforts[str(payload["effort"])] += 1
            if dt:
                timestamps.append(dt)
        elif otype == "event_msg" and payload.get("type") == "token_count":
            info = payload.get("info") if isinstance(payload.get("info"), dict) else {}
            tot = info.get("total_token_usage") if isinstance(info.get("total_token_usage"), dict) else None
            if tot:
                c_in = int(tot.get("input_tokens") or 0)
                c_cache = int(tot.get("cached_input_tokens") or 0)
                c_out = int(tot.get("output_tokens") or 0)
                tok_in += max(0, c_in - prev_in)
                tok_cache += max(0, c_cache - prev_cache)
                tok_out += max(0, c_out - prev_out)
                prev_in = max(prev_in, c_in)
                prev_cache = max(prev_cache, c_cache)
                prev_out = max(prev_out, c_out)
            if dt:
                timestamps.append(dt)
        elif otype == "response_item":
            ptype = payload.get("type")
            role = payload.get("role")
            call_id = payload.get("call_id")
            if ptype in ("function_call", "custom_tool_call"):
                tool_calls += 1
                if contentstudio and not project_worked and isinstance(call_id, str) and call_id:
                    project_calls.pop(call_id, None)
                    expected = _project_shell_call(payload, turn_cwd or cwd_raw)
                    if expected:
                        project_calls[call_id] = expected
                if dt:
                    timestamps.append(dt)
            elif (
                ptype in ("function_call_output", "custom_tool_call_output")
                and isinstance(call_id, str)
                and project_calls.pop(call_id, None) == ptype
                and _shell_execution_receipt(payload)
            ):
                project_worked = True
                project_calls.clear()
            elif ptype == "message" and role == "user":
                txt = _extract_content_text(payload.get("content")).strip()
                if txt and not txt.startswith(BOILERPLATE_PREFIXES):
                    if not contentstudio:
                        prompts.append(sanitize_text(txt)[:240])
                    if dt:
                        timestamps.append(dt)

    if contentstudio and not project_worked:
        return None
    if not contentstudio and project_filter and project_filter.lower() not in cwd_raw.lower():
        return None
    if not timestamps:
        return None

    timestamps.sort()
    active_minutes = compute_active_minutes(timestamps, gap_minutes=GAP_MINUTES)
    return {
        "session_id": session_id,
        "cwd": "ContentStudio" if contentstudio else cwd_raw,
        "start": timestamps[0].isoformat(),
        "end": timestamps[-1].isoformat(),
        "active_minutes": active_minutes,
        "models": dict(models),
        "efforts": dict(efforts),
        "tool_calls": tool_calls,
        "tokens": {"input": tok_in, "cached_input": tok_cache, "output": tok_out},
        "prompts_preview": prompts[:5],
    }


def compute_active_minutes(timestamps: list[datetime], gap_minutes: int = GAP_MINUTES) -> int:
    """Cluster timestamps by gap_minutes so idle breaks are not counted as build time."""
    if not timestamps:
        return 0
    if len(timestamps) == 1:
        return 1
    total_sec = 0.0
    cluster_start = timestamps[0]
    cluster_end = timestamps[0]
    gap = timedelta(minutes=gap_minutes)
    for dt in timestamps[1:]:
        if dt - cluster_end <= gap:
            cluster_end = dt
        else:
            total_sec += max(60.0, (cluster_end - cluster_start).total_seconds())
            cluster_start = dt
            cluster_end = dt
    total_sec += max(60.0, (cluster_end - cluster_start).total_seconds())
    return max(1, round(total_sec / 60.0))


def collect_git_commits(repo_dir: Path) -> list[dict]:
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_dir), "log", "--format=%H%x1f%cI%x1f%s", "-n", "100"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    commits = []
    for line in res.stdout.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 3:
            commits.append({"sha": parts[0][:8], "ts": parts[1], "subject": sanitize_text(parts[2])})
    return commits


def render_markdown(timeline: dict) -> str:
    s = timeline["summary"]
    lines = [
        "# Codex Evidence Timeline",
        "",
        f"- **Generated:** `{timeline['generated_at']}`",
        f"- **Sessions matched:** `{s['session_count']}` · **Active minutes:** `{s['total_active_minutes']}` · **Commits:** `{s['commit_count']}`",
        f"- **Models:** `{json.dumps(s['models'])}` · **Reasoning efforts:** `{json.dumps(s['efforts'])}`",
        "",
        "## Sessions",
        "",
        "| Start | Active (min) | Models | Efforts | Tool Calls | Tokens (in/out) |",
        "|---|---:|---|---|---:|---|",
    ]
    for sess in timeline["sessions"]:
        tok = sess["tokens"]
        lines.append(
            f"| `{sess['start'][:16]}` | {sess['active_minutes']} | `{sess['models']}` | `{sess['efforts']}` | {sess['tool_calls']} | {tok['input']}/{tok['output']} |"
        )
    if not timeline["sessions"]:
        lines.append("| *(no Codex rollout matching ContentStudio yet)* | 0 | — | — | 0 | 0/0 |")
    lines.extend(["", "## Git Commits", ""])
    for c in timeline["commits"]:
        lines.append(f"- `{c['sha']}` ({c['ts'][:16]}) — {c['subject']}")
    if not timeline["commits"]:
        lines.append("- *(no commits yet)*")
    lines.append("")
    return "\n".join(lines)


def build_timeline(repo_dir: Path, codex_root: Path, project_filter: str = "contentstudio") -> dict:
    sessions: list[dict] = []
    if codex_root.is_dir():
        for p in sorted(codex_root.rglob("*.jsonl")):
            parsed = parse_codex_rollout(p, project_filter=project_filter)
            if parsed:
                sessions.append(parsed)

    models_total: Counter[str] = Counter()
    efforts_total: Counter[str] = Counter()
    for sess in sessions:
        models_total.update(sess["models"])
        efforts_total.update(sess["efforts"])

    commits = collect_git_commits(repo_dir)
    return {
        "schema_version": 1,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project_filter": project_filter,
        "summary": {
            "session_count": len(sessions),
            "total_active_minutes": sum(s["active_minutes"] for s in sessions),
            "commit_count": len(commits),
            "models": dict(models_total),
            "efforts": dict(efforts_total),
        },
        "sessions": sessions,
        "commits": commits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export sanitized Codex Evidence Pack timeline.")
    parser.add_argument("--repo", default=".", help="Target repository directory")
    parser.add_argument("--codex-root", default=str(Path.home() / ".codex" / "sessions"), help="Codex sessions directory")
    parser.add_argument("--project", default="contentstudio", help="ContentStudio execution evidence by default. Other values match session cwd substrings.")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    out_dir = repo / "docs" / "codex-evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    timeline = build_timeline(repo, Path(args.codex_root), project_filter=args.project)
    (out_dir / "TIMELINE.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")
    (out_dir / "TIMELINE.md").write_text(render_markdown(timeline), encoding="utf-8")
    print(f"Wrote {out_dir / 'TIMELINE.json'} ({timeline['summary']['session_count']} sessions, {timeline['summary']['commit_count']} commits)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
