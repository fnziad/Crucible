# Crucible

**Heat-test every app or research idea before AI writes line 1.**

AI coding agents rush straight into generating 40 files of bloated code — or launching leaky ML experiments with made-up claims. **Crucible** is a tiny, zero-dependency, file-based **5-gate pre-build protocol** (with a stdlib Python helper) built to run inside **Antigravity, Claude Code, OpenAI Codex, Gemini CLI, Cursor, and OpenCode**.

No web app. No `node_modules`. No paid API keys required.

## Two Built-In Tracks

| Gate | `--track engineering` | `--track research` |
| --- | --- | --- |
| **1. Interview (`01-BRIEF.md`)** | Real pain, smallest v1, explicit cuts, hardware & subscriptions | Falsifiable hypothesis, dataset/splits/leakage risks, target venue, GPU/Colab budget, kill criteria |
| **2. Live Check (`02-RESEARCH.md`, `02-VERDICT.md`)** | GitHub repos, SaaS, Reddit, HN, Issues -> `BUILD` / `FORK_OR_WRAP` / `SHRINK_SCOPE` / `SKIP` | arXiv, OpenAlex, Papers With Code, prior code & shortcut warnings -> `RUN_EXPERIMENTS` / `REPRODUCE_FIRST` / `PIVOT_HYPOTHESIS` / `SKIP` |
| **3. Subscriptions (`03-SUBSCRIPTION-PLAYBOOK.md`)** | Flat-rate plan routing (e.g. ChatGPT Plus \$20 + Claude Pro \$20), quota rules, `recheck_after` | Adds Colab Pro / cloud GPU vs. laptop RAM routing + literature/writing role split |
| **4. Blueprint (`04-PLAN.md`, `tasks.json`)** | Simple stack, `DO NOT BUILD IN V1`, bounded tasks | **Mandatory `frozen_files:` lock** (blocks tasks overlapping eval/data paths!), simple baseline first, git-ratchet plan |
| **5. Starter Brain (`crucible export`)** | `AGENTS.md` (4 coding guardrails), `CLAUDE.md`, `GEMINI.md`, `docs/`, `docs/tasks/`, custom skills | Adds **frozen-eval lock in `AGENTS.md`**, `results.tsv`, `.licenses/DATA_AND_API_TERMS.md`, `experiment-ratchet`, and `paper-writing-integrity` skills |

## Install & Use Anywhere

### Global skill + CLI (`agentskills.io` compatible)

```bash
ln -sfn /path/to/Crucible/.agents/skills/crucible ~/.agents/skills/crucible
# Optional for Claude Code global skills:
ln -sfn /path/to/Crucible/.agents/skills/crucible ~/.claude/skills/crucible

# Global CLI symlink (works from any folder):
mkdir -p ~/.local/bin
ln -sfn /path/to/Crucible/tools/crucible.py ~/.local/bin/crucible
```

### Example Prompts
- **Engineering:** *"Run Crucible (engineering track) on my idea: [pitch]. I have ChatGPT Plus (\$20) and Claude Pro (\$20). Don't write code yet."*
- **Research:** *"Run Crucible (research track) on this ML/bio hypothesis: [idea]. I have Colab Pro and an 8 GB MacBook. Don't start training yet."*

## CLI Reference (Python 3.10+, Zero External Packages)

```bash
crucible doctor                                                         # Check files, skills & real UTC date
crucible boot [--runs-dir runs]                                         # Today's date, 6-month window & active runs
crucible init <slug> [--name "..."] [--track engineering|research]      # Create isolated run folder
crucible init <slug> --repo /path/to/existing/repo                      # Optional read-only repo scan
crucible models [--query text] [--free-only] [--offline]                # Optional live OpenRouter API snapshot
crucible validate <run_dir> [--now YYYY-MM-DD]                          # Deterministic gates + frozen-eval check
crucible export <run_dir> --output <target_dir>                         # Safe export (blocked if invalid)
```

## Standing on Shoulders (Attribution & Optional External Packs)

Crucible stays lean by importing **core patterns** rather than bundling hundreds of files:

- **Experiment ratchet loop (`frozen_files` + `results.tsv`):** Inspired by [`karpathy/autoresearch`](https://github.com/karpathy/autoresearch).
- **4 Core Coding Guardrails (exported into every `AGENTS.md`):** Inspired by [`forrestchang/andrej-karpathy-skills`](https://github.com/forrestchang/andrej-karpathy-skills) (also mirrored at `multica-ai/andrej-karpathy-skills`).
- **Dataset/API `.licenses/` tracking & workflow-to-skill distillation:** Inspired by [`google-deepmind/science-skills`](https://github.com/google-deepmind/science-skills) (Apache 2.0 code / CC-BY 4.0 docs). Need specialized bio/chemistry database tools like AlphaFold, UniProt, or OpenAlex? Install them on demand per project with `npx skills add google-deepmind/science-skills/`.
- **Zero-fabrication paper writing, validity checks & mock peer review:** Informed by [`Orchestra-Research/AI-Research-SKILLs`](https://github.com/Orchestra-Research/AI-Research-SKILLs) and [`K-Dense-AI/scientific-agent-skills`](https://github.com/K-Dense-AI/scientific-agent-skills) (MIT).

## Running Tests

```bash
python3 tools/crucible.py doctor
python3 -m unittest discover -s tests -v
```

## Honest Notes

- Crucible never runs target project code, launches training, pushes to remotes, or bills any API.
- `crucible models` reads OpenRouter's free public API list only; flat-rate subscriptions must always be verified on live provider pages.
- Always honor `recheck_after` dates before building on an old run.

## License

MIT — see [LICENSE](LICENSE).
