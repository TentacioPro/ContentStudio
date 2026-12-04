# Design Studio, Anti-Slop Gates & *Hooked* Content Framework

Distilled from our conversation (`Agent_Engineering_Expanded_2026-11-24.zip` LangChain `Content Studio`, `[local path]`, `[local path]`, and `brainstorming.md`).

---

## 1. Anti-Slop Human Taste Gates (From LangChain `Content Studio` + `#9`)
Generic AI content generators fail because they jump straight from 1 prompt to final copy/video with zero editorial judgment. `ContentStudio` enforces **3 explicit checkpoints**:

1. **Gate 1 — Angle & Hook Selection (Ideation):**
   - Never auto-pick the winning idea. Present 3–5 candidate hooks scored explicitly on:
     - *Source/Trend Specificity* (grounded in real notes, PRs, articles, or analytics — never invented claims)
     - *Hooked Loop Strength* (see Section 2)
     - *Creator's Personal Take* (requires a 1-line human angle/contrarian opinion before proceeding).
2. **Gate 2 — Script & Storyboard Beat Approval (Pre-Render):**
   - Reorder, trim, or rewrite setup, payoff, and closing beats before binding a preview to the approved receipt. The opening hook lasts one to three seconds and the whole story lasts 30–45 seconds.
   - Changing a core source claim **invalidates stale approval** so unreviewed text never ships.
3. **Gate 3 — Pre-Publish & QA Check (Post-Render):**
   - Deterministic QA verifies resolution (`1080×1920`), duration (`30–45s`), loudness (`-16 LUFS`), non-silent audio, and caption sync before the creator signs off on the exact media for the five-channel bundle.

---

## 2. *Hooked* Behavioral Rubric (Original Skill Checklist — No Book PDF Ingestion)
Distill behavioral triggers into a clean `.agents/skills/hooked-retention/SKILL.md` rubric applied to every hook & CTA:
- **External / Internal Trigger (0–3s):** Does the opening line name a specific recurring frustration (`"Why your AI agent claims tests pass when they fail"`) rather than generic hype?
- **Action (Frictionless Payoff):** Can the viewer grasp the core visual/point in the first 5 seconds with sound off (kinetic captions + clear visual beat)?
- **Variable Reward (Curiosity / Insight Gap):** Does the middle deliver an unexpected proof, counterexample, or concrete artifact rather than predictable tips?
- **Investment (Return Loop):** Does the closing beat leave a clean bookmarkable takeaway, template, or next-part curiosity loop (`Saves`, `Comments`, `Profile clicks`)?

---

## 3. Memory Separation (From LangChain `design-agent` & `Knowledge Factory`)
Keep three distinct scopes so context never pollutes across projects:
1. **Shared Brand / Channel Memory:** Tone rules, typography/color palette, SFX mapping, intro/outro cadence (`channel_profile.json`).
2. **Creator Taste Preferences (Personal):** Banned AI-slop phrases, preferred hook styles, pacing speed.
3. **Task-Local Session State:** The single active Short's sources, beats, voice clips, and QA log.
- *Curator rule:* Winning or failed patterns from analytics CSVs are proposed as **Curator updates** to channel rules (requiring owner approval) rather than silent prompt drift.

---

## 4. Five-channel output and analytics feedback
One approved storyboard and matching approved preview supply five packages from the same reviewed source claims.

- **YouTube Shorts:** `.mp4` (`1080×1920`) + `<60`-char high-retention title + description + pinned comment + tags.
- **Instagram Reels:** `.mp4` + 2-line hook caption + save/share CTA + clean hashtags.
- **Threads:** Conversational 1–3 post micro-thread with the contrarian takeaway + question prompt.
- **X (Twitter):** Crisp punchy post or 3-tweet breakdown with concrete proof/metric/screenshot slot.
- **Blog:** BlogKit-based long-form draft with SEO/AEO/GEO checks and `llms.txt` in SPEC-003.

**Closing the loop through CSV/JSON import.** Import real YouTube Studio / IG Insights exports (`viewed vs. swiped away %`, `3-second retention`, `avg % viewed`, `likes/saves`) → correlate with the `hook_type` & `*Hooked* trigger` used → surface **Top Winning Patterns vs. Drop-Off Patterns** for the next ideation run.
