# Codex Prompts & Goal Log (`PROMPTS.md`)

Tracks every goal prompt, spec prompt, and review prompt across `ContentStudio`, paired with the model, reasoning effort, and resulting commit/spec.

---

## Stage 1 — Understand & Bootstrap (`2026-11-26`)

- **Goal Prompt (Locked `2026-11-26`):**
  > Build a local-first Content Creator & Management Studio for English short-form content (`XTTS-v2` local voice clone + `Remotion` + `FFmpeg` + *Hooked* retention triggers + 4-channel export packs for YT Shorts / IG Reels / Threads / X + real CSV/JSON analytics feedback), paired with a key-free hosted Live Demo and complete 8-stage Codex Evidence Pack.
- **Model & Effort Rationale:** `high` reasoning for scope cut (deferring 4-platform live OAuth and cloud GPU hosting while preserving real local voice cloning + real CSV analytics + deterministic Live Demo).
- **Evidence Setup:** `AGENTS.md`, `docs/codex-evidence/*`, `scripts/codex_evidence.py`, `tests/test_codex_evidence.py`.

## Stage 2 · SPEC-001 planning (2026-12-03)

| Role | Prompt | Model and effort | Result |
|---|---|---|---|
| Coordinator | Define the next unfinished spec from the orchestrator brief and the harness plan, then stop at the scope gate. | GPT-6 via Codex Desktop. High requested for the hardware and fit decision, effective setting unverified. | [SPEC-001](../../specs/SPEC-001-voice-and-render-spike.md) · [session digest](sessions/2026-12-03-SPEC-001-plan-coordinator.md) |
