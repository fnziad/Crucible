# Gate 4 — Anti-Bloat / Frozen-Eval Blueprint (`04-PLAN.md` & `tasks.json`)

Keep both engineering builds and scientific experiments lean, testable, and impossible for coding agents to drift or cheat.

## Engineering Track (`04-PLAN.md`)

- **Simplest stack that holds up:** Modular monolith, SQLite/Postgres, plain UI or CLI — no premature microservices, Kubernetes, message brokers, or multi-agent swarms.
- **Real ADRs only:** 2–5 decisions that are genuinely hard to undo (options, choice, reason, when to revisit).
- **Hard `DO NOT BUILD IN V1` list:** Exact extras agents must refuse to add.
- **Verification strategy:** Exact automated test/build/smoke commands.

## Research Track (`04-PLAN.md` — Karpathy `autoresearch` Pattern)

1. **Mandatory `frozen_files:` lock** near the top of `04-PLAN.md`:
   ```markdown
   frozen_files: src/prepare.py, src/eval.py, data/splits/
   ```
   `crucible validate` **blocks export** if `frozen_files` is missing OR if **any** task in `tasks.json` lists a `permitted_scope` that overlaps a frozen file (including `"."` or a parent folder!).
2. **Simple/classical baseline first:** Run and log the simplest honest baseline before any neural model or ablation.
3. **Fixed experiment budget & git ratchet:** State exact step/wall-clock cap per run, locked primary metric, and keep/revert rules using `results.tsv`.
4. **Validity, seeds & shortcut checks:** Number of seeds, leakage assertions, and confounder checks required before making claims.
5. **Hard `DO NOT BUILD IN V1` list:** Cut dashboards, multi-GPU wrappers, or extra ablations until the core signal beats the baseline cleanly.

## Right-Size the Ceremony

Match the task list size to the actual project — never overbuild paperwork for something tiny:
- **Tiny projects (1–5 files, e.g. a pure Markdown skill, single script, or small prompt pack):** **2–3 simple tasks**, no extra test frameworks or heavy ceremony.
- **Standard apps or research studies:** **4–10 bounded tasks**, each fitting one focused coding session.

## Vertical-Slice Tasks (`tasks.json`)

```json
[
  {
    "task_id": "TASK-01",
    "title": "Build leak-free data split verification and classical baseline",
    "owner_subscription": "Claude Pro / Claude Code ($20)",
    "reviewer_subscription": "ChatGPT Plus / Codex ($20)",
    "dependencies": [],
    "permitted_scope": ["src/baselines/", "tests/test_baseline.py"],
    "acceptance_criteria": [
      "Runs end-to-end on tiny smoke subset on CPU",
      "Appends baseline score to results.tsv"
    ],
    "verification_commands": [
      "python3 -m unittest tests/test_baseline.py"
    ],
    "prompt": "Optional custom session prompt (auto-generated cleanly if omitted)."
  }
]
```

Keep `permitted_scope` tight, avoid overlapping scopes across parallel tasks, keep dependencies acyclic, and end every task with a real command that exits `0`.
