# Research Integrity, Experiment Ratchet & Paper Writing Rules

Distilled from **4 battle-tested open-source ecosystems** — kept tiny and engine-agnostic so Crucible works in any agent with zero bloat:

## 1. Frozen-Eval Git Ratchet *(from `karpathy/autoresearch`)*

- **Split read-only vs. editable files strictly:** Data prep, train/val/test splits, and evaluation metrics live in `frozen_files:` (never editable by the experiment agent).
- **One hypothesis per run, fixed budget:** Agree on a tight wall-clock/step cap so runs stay comparable and Colab Compute Units don't burn out.
- **Single log of record (`results.tsv`):** Append every single run — wins, regressions, and crashes — with UTC time, run ID, git commit, hypothesis, locked primary metric, delta vs. baseline, decision (`keep`/`revert`/`crash`), and short notes.
- **Keep/revert discipline:** Commit only genuine improvements over the baseline/best; revert everything else cleanly via git.

## 2. Scientific Validity & Confounder Checks *(from `K-Dense-AI/scientific-agent-skills`)*

Before trusting any win or writing a paper/poster claim:
- Compare against a **simple/classical baseline** on the exact same frozen splits.
- Run **multiple seeds** (or cross-validation folds) and report variance, not just the luckiest seed.
- Explicitly check for **data leakage, train-test duplicates, label shortcuts, and spurious features**.
- State limitations and negative/null results honestly alongside positive findings.

## 3. Zero-Fabrication Paper Writing & Review *(from `Orchestra-Research/AI-Research-SKILLs` & academic writing skills)*

- **No invented facts:** Never invent or "fill in" DOIs, citations, sample sizes, p-values, effect sizes, or ablation numbers.
- **Trace every number:** Every reported metric in prose or tables must point to a real row in `results.tsv` or a verified log; every citation must come from a real `.bib` entry or checked URL.
- **Claim-evidence check:** Before submitting, list every major claim next to its exact supporting figure/table/run ID. Cut or soften any claim without proof.
- **Reviewer-mindset & anti-AI-prose pass:** Do one blunt mock peer review hunting for missing baselines, unclear assumptions, or weak controls — and strip generic AI filler transitions so the writing reads crisp and human.
- **Human accountability:** Authors verify and own every scientific claim before submission.

## 4. External Dataset & API License Tracking *(from `google-deepmind/science-skills`)*

- Record every external dataset, checkpoint, or database API in `.licenses/DATA_AND_API_TERMS.md` (URL, license, commercial/share-alike/citation restrictions, date checked).
- Do not copy bulk restricted third-party data into public Git repos.
