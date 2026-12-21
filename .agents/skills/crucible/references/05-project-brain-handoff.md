# Gate 5 — Project Brain Handoff (Skills, Validate & Export)

Turn the vetted plan into a lightweight starter brain inside the target repo so every coding agent obeys the same rules across sessions.

## 1. Author Tailored Project Skills (`<run_dir>/skills/`)

- **Tiny projects (1–5 files, like a single skill or small script):** Write **0 extra custom meta-skills** unless genuinely needed — do not invent build skills just to tick a box.
- **Larger apps / stacks:** Write **2–4 short, stack-specific skills** (under ~60 lines each, clean YAML `name` + `description` frontmatter — zero generic fluff), e.g., `<project>-testing`, `<project>-db-migrations`, or `<project>-security`.
- **Research note:** Crucible automatically exports `experiment-ratchet` and `paper-writing-integrity` on `--track research`, plus `results.tsv` and `.licenses/DATA_AND_API_TERMS.md`. Only add files in `<run_dir>/skills/` when customizing those or adding domain skills (e.g., `bio-dataset-qc` or `colab-run-budget`).
- **Workflow distillation** *(borrowed from `google-deepmind/science-skills`)*: Whenever a repeatable multi-step lab/build command works cleanly, save it as a short `SKILL.md` so future sessions don't re-figure it out.

*(Optional external domain skills: for deep biology/chemistry databases like AlphaFold/UniProt/OpenAlex, install them on demand in the target project rather than bloating Crucible — e.g., `npx skills add google-deepmind/science-skills/`.)*

## 2. Run Deterministic Validation

```bash
crucible validate <run_dir>
```

Check:
- `valid` is `true` (`error_count: 0`).
- Track-matched verdict, `>= 2` real `https://` URLs, zero `TODO_FILL`/`<insert` placeholders, zero dependency cycles.
- On `research` track: `frozen_files` is set and **zero** tasks overlap any frozen file.
- Review `warnings` (expired `recheck_after`) and `parallel_waves`.

## 3. Get Explicit User Sign-Off (Plain English Only)

Keep task IDs, wave names, and file rules inside the saved run folder — in chat, give a **short, plain everyday English recap**:
- **Decision:** Whether to build, shrink, fork, reproduce first, or skip — and the top existing alternative.
- **Plan & cost:** Which existing subscription(s) cover it and when to re-check (`recheck_after`).
- **What's in vs. what's left out** (+ which data/eval files stay locked on research runs).
- **Build steps:** 2–5 short one-line steps and the exact target folder.

Ask plainly: **"Ready for me to set up `<target_dir>` and start step 1?"**

## 4. Export Safely

```bash
crucible export <run_dir> --output <target_dir>
```

Open `<target_dir>` in **Antigravity, Claude Code, Codex, Gemini CLI, Cursor, or OpenCode** and begin with `docs/tasks/TASK-01.md` — one bounded session at a time.
