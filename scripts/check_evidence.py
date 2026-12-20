"""Check the public evidence pack without access to private Codex rollouts."""

import csv
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scripts.codex_evidence import render_markdown

COMMIT_REF = re.compile(r"[0-9a-f]{7,40}")
ANON_SESSION_ID = re.compile(r"session-[0-9a-f]{12}")
LOCAL_LINK = re.compile(r"\]\(([^():\s]+)\)")
PRIVACY_PATTERNS = (
    ("private Windows user path", re.compile(r"[A-Za-z]:\\+Users\\+", re.IGNORECASE)),
    ("private macOS user path", re.compile(r"/Users/")),
    ("raw UUID session identifier", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)),
    ("non-example email address", re.compile(r"[\w.+-]+@(?!example\.)[\w-]+\.\w+", re.IGNORECASE)),
    ("credential or API key pattern", re.compile(r"(?:sk-[A-Za-z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20}|AKIA[0-9A-Z]{16})")),
)


def check_links(doc_path: Path) -> None:
    text = doc_path.read_text(encoding="utf-8")
    for raw_target in LOCAL_LINK.findall(text):
        target = raw_target.split("#", 1)[0]
        if not target:
            continue
        resolved = (doc_path.parent / target).resolve()
        if not resolved.exists():
            raise ValueError(f"{doc_path.name} has a broken relative link to {raw_target}")


def check_privacy(evidence: Path) -> None:
    for path in sorted(evidence.rglob("*")):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for label, pattern in PRIVACY_PATTERNS:
            match = pattern.search(text)
            if match:
                raise ValueError(f"{path.relative_to(evidence)} contains {label}: {match.group(0)}")


def check_timeline(evidence: Path) -> dict:
    timeline = json.loads((evidence / "TIMELINE.json").read_text(encoding="utf-8"))
    sessions = timeline["sessions"]
    session_ids = {session["session_id"] for session in sessions}
    if len(session_ids) != len(sessions):
        raise ValueError("The timeline repeats a session identifier")
    if any(not ANON_SESSION_ID.fullmatch(session["session_id"]) for session in sessions):
        raise ValueError("TIMELINE.json must use anonymized session-<12hex> identifiers with no raw session IDs")
    if any(session["cwd"] != "ContentStudio" or session["prompts_preview"] for session in sessions):
        raise ValueError("The public timeline contains an unsanitized working directory or prompt preview")

    models: Counter[str] = Counter()
    efforts: Counter[str] = Counter()
    for session in sessions:
        models.update(session["models"])
        efforts.update(session["efforts"])
    expected_summary = {
        "session_count": len(sessions),
        "total_active_minutes": sum(session["active_minutes"] for session in sessions),
        "commit_count": len(timeline["commits"]),
        "models": dict(models),
        "efforts": dict(efforts),
    }
    if expected_summary != timeline["summary"]:
        raise ValueError("TIMELINE.json summary differs from its records")
    actual_md = (evidence / "TIMELINE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    if render_markdown(timeline) != actual_md:
        raise ValueError("TIMELINE.md differs from TIMELINE.json")
    return timeline


def digest_commits(evidence: Path) -> tuple[int, set[str]]:
    digests = sorted((evidence / "sessions").glob("*.md"))
    if not digests:
        raise ValueError("The evidence pack has no session digests")
    commits = set()
    for digest in digests:
        text = digest.read_text(encoding="utf-8").replace("\r\n", "\n")
        parts = text.split("---\n", 2)
        if len(parts) != 3 or parts[0]:
            raise ValueError(f"Missing front matter in {digest.name}")
        for line in parts[1].splitlines():
            key, _, value = line.partition(":")
            cleaned = value.strip().strip("'\"")
            if key == "rollout_session" and cleaned and cleaned != "null":
                if not ANON_SESSION_ID.fullmatch(cleaned):
                    raise ValueError(f"{digest.name} has non-anonymized rollout_session: {cleaned}")
            if key in ("commit", "base_commit", "worker_commit", "hq_tested_public_commit"):
                if cleaned and cleaned != "null":
                    commits.add(cleaned)
    return len(digests), commits


def resolve_commit_ref(reference: str, orig_to_pub: dict[str, str]) -> str:
    if reference in orig_to_pub:
        return orig_to_pub[reference]
    matches = [pub for orig, pub in orig_to_pub.items() if orig.startswith(reference)]
    if len(matches) == 1:
        return matches[0]
    return reference


def check_evidence(repo: Path) -> None:
    evidence = repo / "docs/codex-evidence"
    check_links(evidence / "README.md")
    check_links(evidence / "STAGE_SCORECARD.md")
    check_privacy(evidence)
    timeline = check_timeline(evidence)
    count, raw_references = digest_commits(evidence)

    with (evidence / "PUBLIC_COMMIT_MAP.tsv").open(encoding="utf-8", newline="") as stream:
        mapping = list(csv.DictReader(stream, delimiter="\t"))
    if (
        not mapping
        or len({row["original_commit"] for row in mapping}) != len(mapping)
        or len({row["publication_commit"] for row in mapping}) != len(mapping)
    ):
        raise ValueError("PUBLIC_COMMIT_MAP.tsv is empty or has duplicate entries")
    if any(not COMMIT_REF.fullmatch(sha) or len(sha) != 40 for row in mapping for sha in row.values()):
        raise ValueError("PUBLIC_COMMIT_MAP.tsv must contain full SHA-1 commit IDs")

    orig_to_pub = {row["original_commit"]: row["publication_commit"] for row in mapping}
    references = {resolve_commit_ref(ref, orig_to_pub) for ref in raw_references}
    references.update(row["publication_commit"] for row in mapping)
    references.update(commit["sha"] for commit in timeline["commits"])
    if any(not COMMIT_REF.fullmatch(reference) for reference in references):
        raise ValueError("The evidence contains an invalid Git commit ID")

    objects = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objecttype)"],
        cwd=repo,
        input="".join(f"{reference}\n" for reference in sorted(references)),
        capture_output=True,
        check=True,
        text=True,
    ).stdout.splitlines()
    if objects != ["commit"] * len(references):
        raise ValueError("An evidence commit does not resolve to a Git commit in this checkout")
    print(
        f"Verified {count} evidence digests, {len(timeline['sessions'])} timeline sessions, "
        f"{len(timeline['commits'])} timeline commits, and {len(mapping)} mapped commits."
    )


def main() -> int:
    try:
        check_evidence(Path(__file__).resolve().parents[1])
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(f"Evidence check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
