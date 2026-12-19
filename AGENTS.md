# AGENTS.md · ContentStudio

ContentStudio is a standalone, local-first short-video workflow. Start with the [release brief](docs/RELEASE_BRIEF.md) for the current gate and the [architecture](docs/ARCHITECTURE_AND_SPECS.md) for code ownership.

- Work inside this repo or a scoped worktree. Give each worker one brief, a clear file scope, and a verification target.
- For product behavior, record the acceptance criteria and canonical spec hash before editing code. Keep approval and revision checks in the existing task module.
- Use Python 3.11 and uv. Once the lockfile lands, run `uv sync --locked` and `uv run --locked pytest -q`. Use real loopback HTTP for workflow changes and FFmpeg/FFprobe for media changes. Report any check that could not run.
- Keep the judge path usable with authored fixtures and local dependencies. Keep model tools optional and explicitly configured. Keep auto-posting OAuth out of the MVP. Publish only public-safe code, fixtures, and sanitized evidence. Keep secrets, employer or customer data, private voice samples, and private analytics out of Git.
- HQ records decisions, worker handbacks, model and effort, and verification in the [Codex Evidence Pack](docs/codex-evidence/README.md). Load the relevant [workflow guide](docs/CONTEST_RUBRIC_AND_WORKFLOW.md) or skill when the brief calls for it.
