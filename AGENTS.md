# Crucible — Master Dual-Track Protocol (`AGENTS.md`)

**Heat-test every app or research idea before AI writes line 1.**

**Crucible** is a file-based, engine-agnostic pre-build protocol for AI coding agents (Antigravity, Claude Code, OpenAI Codex, Gemini CLI, Cursor, and OpenCode). It handles **both** software engineering projects (`--track engineering`) and AI/ML/scientific research projects (`--track research`).

## Hard Rules (Every Engine, Every Session)

1. **Resist building (or training) immediately.** Do **not** scaffold app code, run `npm install`, or launch training runs until all 5 gates finish and the user explicitly approves the verdict and plan.
2. **Lock today's real date first.** Run `crucible boot` (or `python3 tools/crucible.py boot`) at the start of every session. Never guess today's date, model names, pricing, or recent papers.
3. **Run real live field research.** Search the live web (last 6–12 months first, plus lasting production/baseline evidence). Never invent URLs, DOIs, star counts, citations, or benchmarks. Mark verified facts separately from practitioner opinions or unverified claims.
4. **Route flat-rate subscriptions & compute first.** Most builders pay for fixed monthly plans (e.g., ChatGPT Plus \$20, Claude Pro/Code \$20, Antigravity, Colab Pro) or run local models — not unlimited API budgets. Protect rolling quota caps and compute hours, give honest keep-vs-swap advice, and stamp every routing sheet with `recheck_after`.
5. **Follow the 4 coding guardrails everywhere:**
   - *Think before coding* (surface assumptions; ask if vague)
   - *Simplicity first* (minimum code, zero speculative abstractions)
   - *Surgical changes* (stay strictly inside `Permitted Scope`)
   - *Goal-driven checks* (verify via real commands, never "looks done")
6. **Protect research integrity (research track):** Always freeze data/evaluation paths via `frozen_files:` in `04-PLAN.md`, log every experiment in `results.tsv`, commit only real metric improvements over a simple baseline, and never fabricate citations or numbers.
7. **Validate before exporting.** Run `crucible validate <run_dir>` and fix every error before running `crucible export <run_dir> --output <target_dir>`.

## The 5-Gate Flow

Load `.agents/skills/crucible/SKILL.md` and read **only** the reference file for the active gate:

1. **Challenge & Interview** (`references/01-challenge-interview.md`) -> `01-BRIEF.md`
2. **Live Reality Check** (`references/02-live-reality-check.md`) -> `02-RESEARCH.md`, `02-VERDICT.md`
3. **Subscription & Compute Routing** (`references/03-subscription-routing.md`) -> `03-SUBSCRIPTION-PLAYBOOK.md`
4. **Anti-Bloat / Frozen-Eval Blueprint** (`references/04-anti-bloat-blueprint.md`) -> `04-PLAN.md`, `tasks.json`
5. **Project Brain Handoff** (`references/05-project-brain-handoff.md` + `references/06-research-integrity-and-writing.md`) -> `<run_dir>/skills/`, `crucible validate`, user sign-off, `crucible export`

## Quick CLI Commands

```bash
crucible doctor
crucible boot
crucible init <slug> --name "My Project" --track engineering|research [--repo /path/to/repo]
crucible models [--query claude] [--free-only] [--offline]
crucible validate runs/<slug>/<YYYY-MM-DD>
crucible export runs/<slug>/<YYYY-MM-DD> --output /path/to/target-project
```
