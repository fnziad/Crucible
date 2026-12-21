# Gate 3 — Subscription & Compute Routing (`03-SUBSCRIPTION-PLAYBOOK.md`)

Most solo builders and researchers run on **flat-rate subscriptions** (e.g., ChatGPT Plus \$20, Claude Pro/Code \$20, Antigravity, Google Colab Pro) and local hardware — not unlimited API bills. Route work around the plans the user *actually* pays for.

## Gather Live Facts First

1. Run `crucible models --query <family>` (optional, free public OpenRouter endpoint, zero API key) to inspect live model IDs, context windows, and API prices as a reference point.
2. Search live pricing/tier pages for the user's **actual flat-rate subscriptions** (current models, rolling 5-hour/weekly limits, IDE/CLI access). Remember: OpenRouter only reflects API pricing, never subscription inclusions.
3. Stamp `recheck_after: YYYY-MM-DD` (default `today + 45 days` from `crucible boot`) so future sessions know when to refresh.

## Assign Roles Clearly

- **Planner / Theory / Critique:** High-reasoning session used sparingly for architecture, hypothesis stress-tests, and tough debugging.
- **Daily Builder / Experiment Coder:** Workhorse coding agent with solid tool loops and generous quota for scoped `TASK-*` sessions.
- **Independent Reviewer / Validity Auditor:** Second model family (when available) to catch blind spots, security bugs, leakage, and over-engineering.
- **Literature Search & Paper Drafting *(research)*:** Strong web/doc-reading session that enforces zero-fabrication citations and plain prose.
- **Heavy Compute / Tests / Local:** Colab Pro / cloud GPU for training & large evals; laptop CPU/`llama.cpp` only for tiny smoke checks, unit tests, or offline/privacy work that fits RAM.

*(If the user only has 1 plan, stay honest: use a fresh context session with strict automated checks as reviewer, or pair with free tiers.)*

## Quota & Compute Protection Habits

- Never burn scarce high-reasoning quota on renaming files, formatting, or trivial boilerplate.
- One task per fresh session; pass `docs/HANDOFF.md` instead of dragging 100k-token chat history.
- Smoke-test data loaders and training loops on tiny subsets/CPU before spending GPU Compute Units.

## Honest Keep / Swap / Add Advice

Never assume the user should buy more tools. State plainly:
- **Keep:** When current plans and compute already cover v1 comfortably.
- **Swap or Add (only if clearly worth it):** Name the exact upgrade/swap, what real bottleneck it removes, and monthly cost change.

Include one short copy-paste prompt for moving cleanly between tools (planner -> builder -> reviewer).
