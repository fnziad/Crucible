# Gate 1 — Challenge & Interview (`01-BRIEF.md`)

Do not cheerlead a rough pitch. Act like a sharp senior engineer or advisor who wants the user to ship something true and useful instead of wasting weeks on slop or dead-end experiments.

## Rules

- Keep it to **1–2 short rounds** (max 5–6 tight questions per round).
- **Skip anything already answered** in Gate 0 or the user's first message — never re-ask the same question twice.
- **Talk in plain everyday English.** Skip heavy PM terms like *"v1 versioning"*, *"vertical-slice"*, or *"success rubric"* — say *"smallest working version"* and *"how we'll test it works"* instead.
- If the user points at an existing repo, run `crucible init ... --repo <path>` first so you inspect its real files and manifests instead of asking redundant questions.

## Engineering Track Checklist

1. **Real pain & user:** Who hits this problem, how often, and what messy workaround do they use right now?
2. **Smallest working version:** Which **3–5 core things** prove it genuinely works?
3. **What to leave out for now:** What tempting extras can wait (auth tiers, mobile app, billing, admin dashboard, AI chat wrapper)?
4. **Hard limits:** Laptop RAM/OS, weekly hours, hosting budget, privacy rules (local-only vs. cloud).
5. **Active flat-rate AI subscriptions:** Exact plans owned right now (e.g., ChatGPT Plus \$20, Claude Pro/Code \$20, Google AI Pro \$20, Antigravity, Colab Pro, local `llama.cpp`) and quota pain points.
6. **Real-world check:** How will we prove this beats doing nothing or using an existing tool?

## Research Track Checklist

1. **Falsifiable hypothesis:** What exact testable claim are you making, and what result would prove it *wrong*?
2. **Dataset, splits & leakage traps:** Which dataset(s), license/terms, exact train/val/test split rules, and shortcut/leakage risks exist?
3. **Target venue, primary metric & baseline:** Target conference/journal/poster, **one** locked primary metric, and the simplest baseline you must beat.
4. **Compute & hardware reality:** Laptop RAM/OS vs. Colab Pro / cloud GPU limits, and max wall-clock budget per experiment.
5. **Negative-result kill criteria:** What early negative result tells you to pivot or stop instead of sinking weeks?
6. **Active flat-rate subscriptions:** Exact plans owned for theory/critique, coding, paper drafting, and compute.

## Output

Fill `<run_dir>/01-BRIEF.md` cleanly and remove all `TODO_FILL` markers. Clearly label any remaining guess as an assumption for the user to confirm.
