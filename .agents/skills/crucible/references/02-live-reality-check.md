# Gate 2 — Live Reality Check (`02-RESEARCH.md` & `02-VERDICT.md`)

Check the real world **as of today** (using the window printed by `crucible boot`) before planning code or experiments.

## Engineering Track — Where to Search

1. **Existing work:** Active open-source GitHub repos, libraries, templates, or built-in OS/SaaS tools that already cover 80%+ of the brief (check last commit date, open issues, license).
2. **Real dev experience:** Reddit (`r/ExperiencedDevs`, `r/LocalLLaMA`, `r/webdev`, `r/selfhosted`, domain subs), Hacker News, and GitHub Issues — hunt for *"migrated off X"*, gotchas, maintenance pain, and hidden costs.
3. **Verdict (`02-VERDICT.md`):**
   - `BUILD` — Clear gap exists; a lean v1 from scratch makes sense.
   - `FORK_OR_WRAP` — An existing repo/tool already covers 70–90%; fork, configure, or wrap it.
   - `SHRINK_SCOPE` — Worth building *only* if cut down to a much smaller v1.
   - `SKIP` — Already solved better for free/cheap, unsustainable upkeep, or weak real pain. *(Blocks export.)*

## Research Track — Where to Search

1. **Prior papers & code:** arXiv, OpenAlex, Papers With Code, PubMed/bioRxiv (when bio), and GitHub implementations (last 6–12 months + foundational baselines). Record real dates, reported metrics, and code/dataset licenses.
2. **Known shortcuts, leakage & reproduction pain:** Search GitHub Issues, Reddit (`r/MachineLearning`, `r/LocalLLaMA`), OpenReview, and HN for benchmark flaws, failed reproductions, class-imbalance traps, or compute gotchas.
3. **Verdict (`02-VERDICT.md`):**
   - `RUN_EXPERIMENTS` — Clear, testable gap fits compute budget and baseline plan.
   - `REPRODUCE_FIRST` — Existing code/baseline must be reproduced and checked for shortcuts before claiming novelty.
   - `PIVOT_HYPOTHESIS` — Prior work already covers the main angle or reveals a flaw; adjust the claim first.
   - `SKIP` — Already solved, infeasible within compute budget, or fatally flawed benchmark/data. *(Blocks export.)*

## Evidence Rules (Both Tracks)

- Include **at least 2 distinct real `https://` URLs** (aim for 4–8 strong primary sources) with dates (`YYYY-MM` or `YYYY-MM-DD`).
- Separate **Verified Facts** (docs, commits, papers, pricing, measured runs) from **Dev Opinions / Unverified Claims** (Reddit/HN posts, unreproduced papers).
- **Never quote unverified numbers:** Do **not** cite GitHub star counts, download counts, or paper metrics from search snippets unless you checked them directly on the primary repo or paper page — otherwise skip the number and just share the link.
- Never invent URLs, DOIs, stars, or benchmarks. If web search is unavailable, say so clearly, mark unverified claims `[UNVERIFIED]`, and ask the user for links.

## Mandatory Check-In After Gate 2

**Stop right after writing `02-RESEARCH.md` and `02-VERDICT.md`.** Do **not** rush straight into Gates 3–5 in the same message. Share a short **3–5 line plain-English check-in**:
- What already exists (top 1–3 links) and the honest **verdict**.
- If the verdict is `SHRINK_SCOPE`, `FORK_OR_WRAP`, `PIVOT_HYPOTHESIS`, or `SKIP`, explain what to cut/fork/change and wait for the user's yes before building the full plan and task list.
