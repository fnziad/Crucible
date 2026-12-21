# Crucible — Master Dual-Track Protocol (`AGENTS.md`)

**Heat-test every app or research idea before AI writes line 1.**

**Crucible** is a file-based, engine-agnostic pre-build protocol for AI coding agents (Antigravity, Claude Code, OpenAI Codex, Gemini CLI, Cursor, and OpenCode). It helps you **discover real ideas from curiosity (optional Gate 0)** and **heat-test them before writing line 1 (Gates 1–5)** — for **both** software engineering projects (`--track engineering`) and AI/ML/scientific research projects (`--track research`).

## Hard Rules (Every Engine, Every Session)

1. **Resist building (or training) immediately.** Do **not** scaffold app code, run `npm install`, or launch training runs until all 5 gates finish and the user explicitly approves the verdict and plan.
2. **Talk in plain everyday English to the human.** Keep strict technical IDs (`TASK-01`, `Wave 1`, `frozen_files`, `verdict`) inside the saved run files — never dump walls of jargon (*"cognitive lenses"*, *"v1 versioning"*, *"eval rubric"*, *"vertical-slice"*) in chat. Keep messages short, clear, and easy to act on.
3. **Pause after Gate 2 before writing Gates 3–5.** Never blast through research, verdict, subscription plan, tasks, and build skills in one giant message. Share a short 3–5 line plain-English check-in on the verdict first and wait for the user's nod (especially for `SHRINK_SCOPE`, `FORK_OR_WRAP`, `PIVOT_HYPOTHESIS`, or `SKIP`).
4. **Lock today's real date first.** Run `crucible boot` (or `python3 tools/crucible.py boot`) at the start of every session. Never guess today's date, model names, pricing, or recent papers.
5. **Run real live field research & never quote unverified numbers.** Search the live web (last 6–12 months first, plus lasting production/baseline evidence). Never invent URLs, DOIs, citations, or benchmarks — and never quote GitHub star counts, download counts, or paper metrics from search snippets unless verified directly on the primary repo or paper page. Mark verified facts separately from practitioner opinions or unverified claims.
6. **Route flat-rate subscriptions & compute first.** Most builders pay for fixed monthly plans (e.g., ChatGPT Plus \$20, Claude Pro/Code \$20, Google AI Pro \$20, Antigravity, Colab Pro) or run local models — not unlimited API budgets. Protect rolling quota caps and compute hours, give honest keep-vs-swap advice, and stamp every routing sheet with `recheck_after`.
7. **Follow the 4 coding guardrails everywhere:**
   - *Think before coding* (surface assumptions; ask if vague)
   - *Simplicity first* (minimum code, zero speculative abstractions)
   - *Surgical changes* (stay strictly inside `Permitted Scope`)
   - *Goal-driven checks* (verify via real commands, never "looks done")
8. **Protect research integrity (research track):** Always freeze data/evaluation paths via `frozen_files:` in `04-PLAN.md`, log every experiment in `results.tsv`, commit only real metric improvements over a simple baseline, and never fabricate citations or numbers.
9. **Validate before exporting.** Run `crucible validate <run_dir>` and fix every error before running `crucible export <run_dir> --output <target_dir>`.

## The Flow (Optional Gate 0 + Gates 1–5)

Load `.agents/skills/crucible/SKILL.md` and read **only** the reference file for the active gate:

0. **Spark Real Ideas *(optional)*** (`references/00-spark-ideas.md`) — Turn a curiosity, topic, or learning note into 1–2 grounded, realistic ideas with a skill-gap bridge and 48-hour micro-test.
1. **Challenge & Interview** (`references/01-challenge-interview.md`) -> `01-BRIEF.md`
2. **Live Reality Check** (`references/02-live-reality-check.md`) -> `02-RESEARCH.md`, `02-VERDICT.md` *(stop for a brief plain-English check-in!)*
3. **Subscription & Compute Routing** (`references/03-subscription-routing.md`) -> `03-SUBSCRIPTION-PLAYBOOK.md`
4. **Anti-Bloat / Frozen-Eval Blueprint** (`references/04-anti-bloat-blueprint.md`) -> `04-PLAN.md`, `tasks.json`
5. **Project Brain Handoff** (`references/05-project-brain-handoff.md` + `references/06-research-integrity-and-writing.md`) -> `<run_dir>/skills/` (only when genuinely needed), `crucible validate`, user sign-off, `crucible export`

## Quick CLI Commands

```bash
crucible doctor
crucible boot
crucible init <slug> --name "My Project" --track engineering|research [--repo /path/to/repo]
crucible models [--query claude] [--free-only] [--offline]
crucible validate runs/<slug>/<YYYY-MM-DD>
crucible export runs/<slug>/<YYYY-MM-DD> --output /path/to/target-project
```
