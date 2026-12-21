---
name: crucible
description: Dual-track pre-build protocol that both sparks grounded project/research ideas from curiosity (optional Gate 0) and heat-tests any software app OR AI/ML/scientific research idea before AI writes line 1 of code or starts training. Interviews briefly in plain English, runs dated live checks (GitHub, Reddit, HN, arXiv, OpenAlex, Papers With Code) with honest [UNVERIFIED] offline tagging, routes flat-rate AI subscriptions and GPU/Colab compute, enforces Karpathy-style coding guardrails and frozen-eval experiment loops, checks paper/citation integrity, and exports a right-sized starter brain.
---

# Crucible (Dual-Track Pre-Build Protocol)

Stop premature coding and premature training runs. Turn a raw software or research idea into a vetted, right-sized, ready-to-run project pack — in **Antigravity, Claude Code, Codex, Gemini CLI, Cursor, or OpenCode**.

## Start Every Run Here

1. Run `crucible boot` (or `python3 tools/crucible.py boot`) to lock **today's real date**, the 6-month live-research window, and default `recheck_after` date.
2. **Talk plainly:** Keep technical IDs (`TASK-01`, `Wave 1`, `verdict`, `frozen_files`) inside the saved files — talk to the user in short, clear, everyday English with zero jargon walls.
3. **Need an idea first?** If the user brings only a topic, curiosity, or learning note (not a concrete pitch), start at **Gate 0** before creating a run folder.
4. Once there is a concrete idea, pick the track (`engineering` or `research`) and create an isolated run folder:
   ```bash
   crucible init <slug> --name "<Project Name>" --track engineering|research [--repo /path/to/repo]
   ```
5. Refuse to write app code or run training until all 5 gates finish and the user says go.

## Step-by-Step Gates

Read **only** the reference file for the gate you are working on:

0. **Gate 0 — Spark Real Ideas *(optional)*:** [references/00-spark-ideas.md](references/00-spark-ideas.md) -> shortlist 1–2 grounded ideas with a learning bridge and 48-hour micro-test.
1. **Gate 1 — Challenge & Interview:** [references/01-challenge-interview.md](references/01-challenge-interview.md) -> fill `01-BRIEF.md`. *(Skip questions already answered in Gate 0.)*
2. **Gate 2 — Live Reality Check:** [references/02-live-reality-check.md](references/02-live-reality-check.md) -> fill `02-RESEARCH.md` & `02-VERDICT.md`. **PAUSE here** and share a 3–5 line plain-English check-in before running Gates 3–5. *(Stop on `SKIP`.)*
3. **Gate 3 — Subscription & Compute Routing:** [references/03-subscription-routing.md](references/03-subscription-routing.md) -> optional `crucible models`, live tier search, fill `03-SUBSCRIPTION-PLAYBOOK.md`.
4. **Gate 4 — Anti-Bloat / Frozen-Eval Blueprint:** [references/04-anti-bloat-blueprint.md](references/04-anti-bloat-blueprint.md) -> fill `04-PLAN.md` (with `frozen_files:` on research track!) & `tasks.json`. *(Keep tiny projects to 2–3 simple tasks.)*
5. **Gate 5 — Project Brain Handoff:** [references/05-project-brain-handoff.md](references/05-project-brain-handoff.md) (+ [references/06-research-integrity-and-writing.md](references/06-research-integrity-and-writing.md) for research) -> add custom skills only when genuinely useful, run `crucible validate <run_dir>`, give a short plain-English recap for GO approval, run `crucible export <run_dir> --output <target_dir>`.

## If Blocked

- **No web search tool available:** Say so openly, ask the user for 2–3 real links/papers, and never invent URLs, DOIs, or model specs.
- **Validation fails:** Fix the exact error reported by `crucible validate` (including any frozen-eval path overlap) — never skip validation.
- **Verdict is `SKIP` / `FORK_OR_WRAP` / `REPRODUCE_FIRST`:** Be direct and honest; do not push building from scratch or launching blind ablations.
