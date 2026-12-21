#!/usr/bin/env python3
"""Zero-dependency CLI & deterministic guardrails for the Crucible dual-track pre-build protocol."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

VERSION = "0.1.0"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = REPO_ROOT / "runs"
DEFAULT_MODELS_CACHE = Path.home() / ".cache" / "crucible" / "openrouter_models.json"
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

VALID_TRACKS = {"engineering", "research"}

VALID_EXPORT_VERDICTS_BY_TRACK: Dict[str, set[str]] = {
    "engineering": {"BUILD", "FORK_OR_WRAP", "SHRINK_SCOPE"},
    "research": {"RUN_EXPERIMENTS", "REPRODUCE_FIRST", "PIVOT_HYPOTHESIS"},
}

REQUIRED_REPO_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".agents/skills/crucible/SKILL.md",
    ".agents/skills/crucible/references/00-spark-ideas.md",
    ".agents/skills/crucible/references/01-challenge-interview.md",
    ".agents/skills/crucible/references/02-live-reality-check.md",
    ".agents/skills/crucible/references/03-subscription-routing.md",
    ".agents/skills/crucible/references/04-anti-bloat-blueprint.md",
    ".agents/skills/crucible/references/05-project-brain-handoff.md",
    ".agents/skills/crucible/references/06-research-integrity-and-writing.md",
]

REQUIRED_RUN_FILES = [
    "01-BRIEF.md",
    "02-RESEARCH.md",
    "02-VERDICT.md",
    "03-SUBSCRIPTION-PLAYBOOK.md",
    "04-PLAN.md",
    "tasks.json",
]

PLACEHOLDER_CHECK_FILES = [
    "01-BRIEF.md",
    "02-RESEARCH.md",
    "02-VERDICT.md",
    "03-SUBSCRIPTION-PLAYBOOK.md",
    "04-PLAN.md",
]

PLACEHOLDER_PATTERNS = ("TODO_FILL", "<insert")

IGNORE_SCAN_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".next",
    "dist",
    "build",
    ".pytest_cache",
    ".DS_Store",
}

KNOWN_MANIFESTS = {
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "Gemfile",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "Makefile",
    "tsconfig.json",
    "README.md",
}

SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
URL_RE = re.compile(r"https://[^\s)>\]]+")
VERDICT_RE = re.compile(r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?verdict(?:\*\*)?\s*:\s*(.+?)\s*$")
RECHECK_RE = re.compile(
    r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?recheck_after(?:\*\*)?\s*:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\b"
)
FROZEN_RE = re.compile(r"(?im)^\s*(?:[-*]\s*)?(?:\*\*)?frozen_files(?:\*\*)?\s*:\s*(.+?)\s*$")

DEFAULT_RESULTS_TSV_HEADER = (
    "timestamp_utc\trun_id\tgit_commit\thypothesis\tprimary_metric\tbaseline_delta\tdecision\tnotes\n"
)


class PathTraversalSecurityError(PermissionError):
    """Raised when an output path attempts to escape its designated root directory."""


def utc_now(reference_now: Optional[datetime.datetime] = None) -> datetime.datetime:
    """Return current UTC datetime (or normalize injected reference_now for tests)."""
    if reference_now is None:
        return datetime.datetime.now(datetime.timezone.utc)
    if reference_now.tzinfo is None:
        return reference_now.replace(tzinfo=datetime.timezone.utc)
    return reference_now.astimezone(datetime.timezone.utc)


def parse_reference_date(date_str: Optional[str]) -> Optional[datetime.datetime]:
    """Parse an optional YYYY-MM-DD string into a UTC midnight datetime."""
    if not date_str:
        return None
    parsed = datetime.date.fromisoformat(date_str.strip())
    return datetime.datetime(parsed.year, parsed.month, parsed.day, tzinfo=datetime.timezone.utc)


def is_expired(recheck_after: str, reference_now: Optional[datetime.datetime] = None) -> bool:
    """Return True if a YYYY-MM-DD recheck_after date is strictly before today's UTC date."""
    target = datetime.date.fromisoformat(recheck_after.strip())
    today = utc_now(reference_now).date()
    return target < today


def safe_resolve_within(base_dir: Path, relative_target: str) -> Path:
    """Resolve relative_target inside base_dir and reject any path traversal outside base_dir."""
    if (
        not relative_target
        or "\x00" in relative_target
        or relative_target.startswith("/")
        or "\\" in relative_target
    ):
        raise PathTraversalSecurityError(f"Unsafe path rejected: '{relative_target}'")
    resolved_base = base_dir.resolve()
    resolved_target = (resolved_base / relative_target).resolve()
    try:
        resolved_target.relative_to(resolved_base)
    except ValueError as exc:
        raise PathTraversalSecurityError(
            f"Path traversal detected: '{relative_target}' escapes '{resolved_base}'."
        ) from exc
    return resolved_target


def slugify(text: str) -> str:
    """Convert arbitrary text into a safe lowercase slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or "project"


def normalize_scope(scope: str) -> str:
    """Normalize a repo-relative path scope for overlap detection."""
    s = scope.strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    s = s.rstrip("/")
    return s or "."


def scopes_overlap(scopes_a: Sequence[str], scopes_b: Sequence[str]) -> bool:
    """Return True if two scope lists share identical or parent/child overlapping paths."""
    norm_a = [normalize_scope(x) for x in scopes_a if x and x.strip()]
    norm_b = [normalize_scope(x) for x in scopes_b if x and x.strip()]
    for a in norm_a:
        for b in norm_b:
            if a == "." or b == "." or a == b:
                return True
            if a.startswith(b + "/") or b.startswith(a + "/"):
                return True
    return False


def detect_dependency_cycles(tasks: Sequence[Dict[str, Any]]) -> List[List[str]]:
    """Detect circular dependencies or unknown dependency references in a task list."""
    task_map = {str(t.get("task_id", "")): t for t in tasks if t.get("task_id")}
    cycles: List[List[str]] = []
    visited: Dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited
    path: List[str] = []

    def dfs(node_id: str) -> None:
        visited[node_id] = 1
        path.append(node_id)
        task = task_map.get(node_id)
        if task:
            deps = task.get("dependencies") or []
            for dep_id in deps:
                dep = str(dep_id)
                if dep not in task_map:
                    cycles.append([node_id, f"UNKNOWN_DEP:{dep}"])
                    continue
                state = visited.get(dep, 0)
                if state == 1:
                    idx = path.index(dep)
                    cycles.append(path[idx:] + [dep])
                elif state == 0:
                    dfs(dep)
        path.pop()
        visited[node_id] = 2

    for t in tasks:
        tid = str(t.get("task_id", ""))
        if tid and visited.get(tid, 0) == 0:
            dfs(tid)

    return cycles


def compute_parallel_waves(tasks: Sequence[Dict[str, Any]]) -> List[List[str]]:
    """Group tasks into safe parallel waves respecting dependencies and scope overlap."""
    if not tasks or detect_dependency_cycles(tasks):
        return []

    completed: set[str] = set()
    remaining = list(tasks)
    waves: List[List[str]] = []

    while remaining:
        ready = [
            t
            for t in remaining
            if all(str(d) in completed for d in (t.get("dependencies") or []))
        ]
        if not ready:
            break

        wave_ids: List[str] = []
        wave_scopes: List[str] = []
        for t in ready:
            t_scopes = list(t.get("permitted_scope") or [])
            if not wave_ids or not scopes_overlap(t_scopes, wave_scopes):
                wave_ids.append(str(t["task_id"]))
                wave_scopes.extend(t_scopes)

        waves.append(wave_ids)
        completed.update(wave_ids)
        remaining = [t for t in remaining if str(t["task_id"]) not in completed]

    return waves


def scan_repo_summary(repo_path: Path) -> Dict[str, Any]:
    """Read-only summary of an existing repository (manifests, top files, depth-2 tree)."""
    resolved = repo_path.resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise FileNotFoundError(f"Repository path not found or not a directory: {repo_path}")

    top_level_files: List[str] = []
    manifests: List[str] = []
    tree_depth_2: List[str] = []

    for entry in sorted(resolved.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if entry.name in IGNORE_SCAN_DIRS:
            continue
        if entry.is_dir():
            tree_depth_2.append(f"{entry.name}/")
            try:
                children = sorted(entry.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except PermissionError:
                continue
            for child in children[:25]:
                if child.name in IGNORE_SCAN_DIRS:
                    continue
                suffix = "/" if child.is_dir() else ""
                tree_depth_2.append(f"  {entry.name}/{child.name}{suffix}")
                if child.is_file() and child.name in KNOWN_MANIFESTS:
                    manifests.append(f"{entry.name}/{child.name}")
        elif entry.is_file():
            top_level_files.append(entry.name)
            tree_depth_2.append(entry.name)
            if entry.name in KNOWN_MANIFESTS:
                manifests.append(entry.name)

    return {
        "path": str(resolved),
        "top_level_files": top_level_files[:40],
        "manifests": sorted(set(manifests)),
        "tree_depth_2": tree_depth_2[:120],
    }


def extract_verdict(text: str) -> Optional[str]:
    """Extract normalized verdict token from 02-VERDICT.md."""
    match = VERDICT_RE.search(text)
    if not match:
        return None
    raw = match.group(1).strip().strip("`*'\"").upper()
    token = raw.split()[0] if raw else ""
    return token or None


def extract_recheck_after(text: str) -> Optional[str]:
    """Extract YYYY-MM-DD recheck_after date from 03-SUBSCRIPTION-PLAYBOOK.md."""
    match = RECHECK_RE.search(text)
    return match.group(1) if match else None


def extract_frozen_files(plan_text: str) -> List[str]:
    """Extract comma-separated frozen_files paths from 04-PLAN.md."""
    match = FROZEN_RE.search(plan_text)
    if not match:
        return []
    raw = match.group(1).strip()
    items: List[str] = []
    for part in raw.split(","):
        cleaned = part.strip().strip("`*'\"").strip()
        if cleaned:
            items.append(cleaned)
    return items


def extract_https_urls(text: str) -> List[str]:
    """Return distinct https:// URLs found in markdown text."""
    seen: set[str] = set()
    urls: List[str] = []
    for raw in URL_RE.findall(text):
        cleaned = raw.rstrip(".,;:'\"`")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            urls.append(cleaned)
    return urls


def find_placeholders(text: str) -> List[str]:
    """Return matched unfilled placeholder markers in text."""
    low = text.lower()
    return [pat for pat in PLACEHOLDER_PATTERNS if pat.lower() in low]


def _load_run_meta(run_dir: Path) -> Dict[str, Any]:
    meta_path = run_dir / "run_meta.json"
    if not meta_path.is_file():
        return {}
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def validate_run_dir(run_dir: Path, reference_now: Optional[datetime.datetime] = None) -> Dict[str, Any]:
    """Deterministically validate a Crucible run directory before export."""
    errors: List[str] = []
    warnings: List[str] = []
    now = utc_now(reference_now)

    if not run_dir.exists() or not run_dir.is_dir():
        return {
            "valid": False,
            "track": None,
            "verdict": None,
            "frozen_files": [],
            "error_count": 1,
            "warning_count": 0,
            "errors": [f"Run directory not found: {run_dir}"],
            "warnings": [],
            "parallel_waves": [],
            "checked_against_date": now.date().isoformat(),
        }

    meta = _load_run_meta(run_dir)
    track = str(meta.get("track") or "engineering").strip().lower()
    if track not in VALID_TRACKS:
        errors.append(f"Invalid track '{track}' in run_meta.json. Allowed: {', '.join(sorted(VALID_TRACKS))}.")
        allowed_verdicts: set[str] = set()
    else:
        allowed_verdicts = VALID_EXPORT_VERDICTS_BY_TRACK[track]

    for rel in REQUIRED_RUN_FILES:
        if not (run_dir / rel).is_file():
            errors.append(f"Missing required file: {rel}")

    verdict: Optional[str] = None
    verdict_path = run_dir / "02-VERDICT.md"
    if verdict_path.is_file():
        verdict = extract_verdict(verdict_path.read_text(encoding="utf-8"))
        if not verdict:
            errors.append("02-VERDICT.md is missing a 'verdict: <VALUE>' line.")
        elif verdict == "PENDING":
            errors.append("Gate 2 verdict is still PENDING. Finish live research and decide before exporting.")
        elif verdict == "SKIP":
            errors.append("Verdict is SKIP — refusing to export a starter pack for a rejected idea.")
        elif allowed_verdicts and verdict not in allowed_verdicts:
            errors.append(
                f"Invalid verdict '{verdict}' for track '{track}'. "
                f"Allowed export verdicts: {', '.join(sorted(allowed_verdicts))}."
            )

    research_path = run_dir / "02-RESEARCH.md"
    if research_path.is_file():
        urls = extract_https_urls(research_path.read_text(encoding="utf-8"))
        if len(urls) < 2:
            errors.append(
                f"02-RESEARCH.md must include at least 2 distinct https:// source URLs (found {len(urls)})."
            )

    for rel in PLACEHOLDER_CHECK_FILES:
        fpath = run_dir / rel
        if fpath.is_file():
            hits = find_placeholders(fpath.read_text(encoding="utf-8"))
            if hits:
                errors.append(f"{rel} still contains unfilled placeholder marker(s): {', '.join(hits)}")

    playbook_path = run_dir / "03-SUBSCRIPTION-PLAYBOOK.md"
    if playbook_path.is_file():
        recheck = extract_recheck_after(playbook_path.read_text(encoding="utf-8"))
        if not recheck:
            warnings.append("03-SUBSCRIPTION-PLAYBOOK.md is missing a 'recheck_after: YYYY-MM-DD' date.")
        else:
            try:
                if is_expired(recheck, reference_now=now):
                    warnings.append(
                        f"Subscription playbook expired (recheck_after: {recheck}, today: {now.date().isoformat()}). "
                        "Refresh live models/pricing before building."
                    )
            except ValueError:
                warnings.append(f"Invalid recheck_after date format: '{recheck}'.")

    frozen_files: List[str] = []
    plan_path = run_dir / "04-PLAN.md"
    if plan_path.is_file():
        plan_text = plan_path.read_text(encoding="utf-8")
        frozen_files = extract_frozen_files(plan_text)
        if track == "research":
            real_frozen = [f for f in frozen_files if not find_placeholders(f)]
            if not real_frozen:
                errors.append(
                    "Research track requires a non-empty 'frozen_files: <path1>, <path2>' line in 04-PLAN.md "
                    "(read-only data/eval lock)."
                )
            frozen_files = real_frozen

    parallel_waves: List[List[str]] = []
    tasks_path = run_dir / "tasks.json"
    if tasks_path.is_file():
        try:
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"tasks.json is invalid JSON: {exc}")
            tasks_data = None

        if tasks_data is not None:
            if not isinstance(tasks_data, list) or not tasks_data:
                errors.append("tasks.json must be a non-empty JSON list of vertical-slice tasks.")
            else:
                seen_ids: set[str] = set()
                for idx, task in enumerate(tasks_data):
                    if not isinstance(task, dict):
                        errors.append(f"tasks.json[{idx}] must be a JSON object.")
                        continue
                    tid = str(task.get("task_id", "")).strip()
                    if not tid:
                        errors.append(f"tasks.json[{idx}] is missing 'task_id'.")
                    elif not SAFE_ID_RE.match(tid):
                        errors.append(f"tasks.json[{idx}] has unsafe task_id '{tid}'.")
                    elif tid in seen_ids:
                        errors.append(f"Duplicate task_id in tasks.json: '{tid}'.")
                    else:
                        seen_ids.add(tid)

                    if not str(task.get("title", "")).strip():
                        errors.append(f"Task '{tid or idx}' is missing 'title'.")
                    for list_field in ("permitted_scope", "acceptance_criteria", "verification_commands"):
                        val = task.get(list_field)
                        if not isinstance(val, list) or not [x for x in val if str(x).strip()]:
                            errors.append(f"Task '{tid or idx}' must define a non-empty '{list_field}' list.")
                    deps = task.get("dependencies", [])
                    if not isinstance(deps, list):
                        errors.append(f"Task '{tid or idx}' field 'dependencies' must be a list.")

                    if track == "research" and frozen_files:
                        t_scopes = task.get("permitted_scope")
                        if isinstance(t_scopes, list):
                            for scope in t_scopes:
                                if scopes_overlap([str(scope)], frozen_files):
                                    errors.append(
                                        f"Frozen-eval violation: task '{tid or idx}' permitted_scope "
                                        f"'{scope}' overlaps frozen_files ({', '.join(frozen_files)})."
                                    )

                cycles = detect_dependency_cycles(tasks_data)
                if cycles:
                    for cycle in cycles:
                        errors.append(f"Dependency cycle or unknown reference: {' -> '.join(cycle)}")
                else:
                    parallel_waves = compute_parallel_waves(tasks_data)

    return {
        "valid": len(errors) == 0,
        "track": track,
        "verdict": verdict,
        "frozen_files": frozen_files,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "parallel_waves": parallel_waves,
        "checked_against_date": now.date().isoformat(),
    }


def _bullet_lines(items: Sequence[Any], empty_text: str = "- (none)") -> str:
    cleaned = [str(x).strip() for x in items if str(x).strip()]
    if not cleaned:
        return empty_text
    return "\n".join(f"- {item}" for item in cleaned)


def render_task_markdown(task: Dict[str, Any]) -> str:
    """Render one bounded task contract into a Markdown file."""
    tid = str(task.get("task_id", "TASK"))
    title = str(task.get("title", "Untitled Task"))
    owner = str(task.get("owner_subscription") or "Unassigned")
    reviewer = str(task.get("reviewer_subscription") or "Different model family or human review")
    deps = task.get("dependencies") or []
    scopes = task.get("permitted_scope") or []
    criteria = task.get("acceptance_criteria") or []
    commands = task.get("verification_commands") or []
    prompt = str(task.get("prompt") or "").strip()

    if not prompt:
        prompt = (
            f"Work strictly on {tid}: {title}.\n"
            "Read AGENTS.md, docs/PLAN.md, docs/SUBSCRIPTION-PLAYBOOK.md, and docs/HANDOFF.md first.\n"
            f"Only edit files inside: {', '.join(str(s) for s in scopes)}.\n"
            f"Run: {' && '.join(str(c) for c in commands)}.\n"
            "Stop after this task and update docs/HANDOFF.md."
        )

    return (
        f"# {tid}: {title}\n\n"
        f"- **Owner Subscription / Tool:** {owner}\n"
        f"- **Independent Reviewer:** {reviewer}\n"
        f"- **Dependencies:** {', '.join(str(d) for d in deps) if deps else 'None'}\n\n"
        f"## Permitted Scope (Do NOT edit outside this list)\n"
        f"{_bullet_lines(scopes)}\n\n"
        f"## Acceptance Criteria\n"
        f"{_bullet_lines(criteria)}\n\n"
        f"## Verification Commands\n"
        f"```bash\n" + "\n".join(str(c) for c in commands) + "\n```\n\n"
        f"## Copy-Paste Session Prompt\n"
        f"```text\n{prompt}\n```\n"
    )


def _default_research_skills(frozen_files: Sequence[str]) -> Dict[str, str]:
    frozen_list = ", ".join(f"`{f}`" for f in frozen_files) if frozen_files else "(see docs/PLAN.md)"
    return {
        ".agents/skills/experiment-ratchet/SKILL.md": (
            "---\n"
            "name: experiment-ratchet\n"
            "description: Disciplined single-metric experiment loop inspired by karpathy/autoresearch. "
            "Keeps data/evaluation files frozen, runs fixed-budget experiments, logs every run to results.tsv, "
            "and commits only genuine improvements.\n"
            "---\n\n"
            "# Experiment Ratchet Loop\n\n"
            f"- **Frozen files (STRICTLY READ-ONLY):** {frozen_list}\n"
            "- Never modify splits, label cleaning, metric formulas, or test sets to chase higher scores.\n"
            "- Run the simple/classical baseline first before neural or complex ablations.\n\n"
            "## Loop Steps\n"
            "1. State one clear hypothesis before editing code.\n"
            "2. Change only the allowed experiment/model file(s) inside your task's `Permitted Scope`.\n"
            "3. Run within the agreed time/compute cap (use Colab Pro / cloud GPU for heavy runs).\n"
            "4. Record every single run (wins, losses, and crashes) in `results.tsv`.\n"
            "5. Keep the git commit **only** if the locked primary metric beats the baseline/best cleanly; "
            "otherwise revert and note why.\n"
        ),
        ".agents/skills/paper-writing-integrity/SKILL.md": (
            "---\n"
            "name: paper-writing-integrity\n"
            "description: Zero-fabrication scientific writing and review rules. Traces every number to results.tsv, "
            "verifies every citation/DOI, checks confounders/leakage/seeds, and cuts generic AI prose.\n"
            "---\n\n"
            "# Paper Writing & Scientific Integrity\n\n"
            "## Hard Rules\n"
            "1. **Zero fabrication:** Never invent citations, DOIs, sample sizes, p-values, effect sizes, or ablation rows.\n"
            "2. **Trace every claim:** Every reported metric must point directly to a row in `results.tsv` or a verified log; "
            "every citation must exist in a verified `.bib` or primary paper link.\n"
            "3. **Validity check first:** Explicitly inspect baselines, random seeds, dataset leakage, shortcut features, "
            "and confounders before drafting strong claims.\n"
            "4. **Mock peer review & plain prose:** Critique your own draft for claim-vs-evidence gaps and strip generic AI filler.\n"
            "5. **Human sign-off:** Treat drafted prose as assistant output; authors verify every claim before submission.\n"
        ),
    }


def build_export_files(
    run_dir: Path,
    track: str,
    frozen_files: Sequence[str],
    parallel_waves: List[List[str]],
) -> Dict[str, str]:
    """Assemble the portable starter brain for the target project."""
    meta = _load_run_meta(run_dir)
    project_name = str(meta.get("project_name") or run_dir.parent.name)
    tasks = json.loads((run_dir / "tasks.json").read_text(encoding="utf-8"))
    first_task = tasks[0]["task_id"] if tasks else "TASK-01"
    waves_lines = "\n".join(
        f"- Wave {i + 1}: {', '.join(f'`{tid}`' for tid in wave)}"
        for i, wave in enumerate(parallel_waves)
    ) or "- (run tasks sequentially)"

    research_block = ""
    if track == "research":
        frozen_bullets = _bullet_lines([f"`{f}`" for f in frozen_files])
        research_block = (
            "\n## Research Integrity & Frozen-Eval Lock\n"
            "The following data/evaluation files are **strictly read-only** for every coding agent:\n"
            f"{frozen_bullets}\n\n"
            "- Log **every** experiment run (including regressions and crashes) in `results.tsv`.\n"
            "- Keep a commit **only** if the locked primary metric genuinely beats the baseline/previous best; "
            "otherwise revert.\n"
            "- **Zero fabrication:** Never invent citations, DOIs, sample sizes, or metrics. Every claim must trace to "
            "`results.tsv` or a verified source.\n"
            "- Track third-party dataset/API terms inside `.licenses/DATA_AND_API_TERMS.md`.\n"
        )

    files: Dict[str, str] = {
        "AGENTS.md": (
            f"# {project_name} — Build Rules (`AGENTS.md`)\n\n"
            f"Track: **`{track}`** | Vetted and scoped with **Crucible**. Follow these rules in every coding session "
            "(Antigravity, Claude Code, OpenAI Codex, Gemini CLI, Cursor, or OpenCode).\n\n"
            "## Core Coding Guardrails\n"
            "1. **Think before coding:** Surface assumptions and ask when requirements are unclear instead of guessing silently.\n"
            "2. **Simplicity first:** Write the minimum code needed; avoid speculative abstractions and unrequested features.\n"
            "3. **Surgical changes:** Edit only files inside the active task's `Permitted Scope`; leave unrelated code intact.\n"
            "4. **Goal-driven checks:** Run every command under `Verification Commands` before claiming a task is done.\n\n"
            "## Session Rules\n"
            "1. Read `docs/PLAN.md`, `docs/SUBSCRIPTION-PLAYBOOK.md`, and `docs/HANDOFF.md` before changing code.\n"
            f"2. Work **one bounded task** (`docs/tasks/TASK-*.md`) per session — start with `{first_task}`.\n"
            "3. Respect `DO NOT BUILD IN V1` in `docs/PLAN.md`.\n"
            "4. Update `docs/HANDOFF.md` with what changed, verification output, and the next task.\n"
            "5. Load matching project skills from `.agents/skills/` whenever relevant.\n"
            f"{research_block}\n"
            "## Task Waves\n"
            f"{waves_lines}\n"
        ),
        "CLAUDE.md": (
            "@AGENTS.md\n\n"
            "## Quick Pointers\n"
            "- Current status & next task: `docs/HANDOFF.md`\n"
            "- Task contracts: `docs/tasks/`\n"
            "- Project skills: `.agents/skills/`\n"
        ),
        "GEMINI.md": "@AGENTS.md\n",
        "docs/BRIEF.md": (run_dir / "01-BRIEF.md").read_text(encoding="utf-8"),
        "docs/RESEARCH.md": (run_dir / "02-RESEARCH.md").read_text(encoding="utf-8"),
        "docs/VERDICT.md": (run_dir / "02-VERDICT.md").read_text(encoding="utf-8"),
        "docs/SUBSCRIPTION-PLAYBOOK.md": (run_dir / "03-SUBSCRIPTION-PLAYBOOK.md").read_text(encoding="utf-8"),
        "docs/PLAN.md": (run_dir / "04-PLAN.md").read_text(encoding="utf-8"),
        "docs/HANDOFF.md": (
            f"# Session Handoff — {project_name}\n\n"
            f"- **Track:** `{track}`\n"
            f"- **Status:** Ready to start `{first_task}`\n"
            "- **Completed Tasks:** None yet\n"
            "- **Last Verification Output:** N/A\n"
            f"- **Next Task:** `docs/tasks/{first_task}.md`\n"
            "- **Open Blockers / Decisions:** None\n"
        ),
    }

    for task in tasks:
        tid = str(task["task_id"])
        files[f"docs/tasks/{tid}.md"] = render_task_markdown(task)

    if track == "research":
        files["results.tsv"] = DEFAULT_RESULTS_TSV_HEADER
        files[".licenses/DATA_AND_API_TERMS.md"] = (
            f"# Dataset & External API License Tracker — {project_name}\n\n"
            "Track every external dataset, checkpoint, or database API before running experiments or publishing results "
            "(inspired by `google-deepmind/science-skills`).\n\n"
            "| Source / Dataset / API | URL | License / Terms | Restrictions (commercial / share-alike / citation) | Checked Date |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| Example | https://... | MIT / CC-BY-4.0 / Custom | Add citation & usage rules | YYYY-MM-DD |\n"
        )
        files.update(_default_research_skills(frozen_files))

    return files


def cmd_doctor() -> int:
    checks: Dict[str, bool] = {}
    missing: List[str] = []
    for rel in REQUIRED_REPO_FILES:
        ok = (REPO_ROOT / rel).is_file()
        checks[rel] = ok
        if not ok:
            missing.append(rel)

    healthy = not missing
    payload = {
        "status": "healthy" if healthy else "incomplete",
        "version": VERSION,
        "python_version": sys.version.split()[0],
        "utc_date": utc_now().date().isoformat(),
        "repo_root": str(REPO_ROOT),
        "checks": checks,
        "missing": missing,
    }
    print(json.dumps(payload, indent=2))
    return 0 if healthy else 1


def cmd_boot(runs_dir: Path) -> int:
    now_utc = utc_now()
    now_local = datetime.datetime.now().astimezone()
    research_since = (now_utc.date() - datetime.timedelta(days=183)).isoformat()
    recheck_default = (now_utc.date() + datetime.timedelta(days=45)).isoformat()

    lines = [
        f"Crucible v{VERSION} | UTC: {now_utc.date().isoformat()} | Local: {now_local.strftime('%Y-%m-%d %H:%M %Z')}",
        f"Live research window: last 6 months (since {research_since}) | Default recheck_after: {recheck_default}",
        f"Tracks: engineering | research | Root: {REPO_ROOT}",
        "Flow: Gate 0 Spark (optional) -> Gates 1-5 Vet & Export",
    ]

    found_runs: List[str] = []
    if runs_dir.is_dir():
        for slug_dir in sorted(runs_dir.iterdir()):
            if not slug_dir.is_dir() or slug_dir.name.startswith("."):
                continue
            for date_dir in sorted(slug_dir.iterdir()):
                if not date_dir.is_dir():
                    continue
                meta = _load_run_meta(date_dir)
                track = str(meta.get("track") or "engineering")
                verdict = "?"
                stale_tag = ""
                vp = date_dir / "02-VERDICT.md"
                if vp.is_file():
                    verdict = extract_verdict(vp.read_text(encoding="utf-8")) or "?"
                pp = date_dir / "03-SUBSCRIPTION-PLAYBOOK.md"
                if pp.is_file():
                    recheck = extract_recheck_after(pp.read_text(encoding="utf-8"))
                    if recheck:
                        try:
                            if is_expired(recheck, reference_now=now_utc):
                                stale_tag = f" [STALE: {recheck}]"
                        except ValueError:
                            stale_tag = " [INVALID recheck_after]"
                found_runs.append(
                    f"  - {slug_dir.name}/{date_dir.name} [{track}] (verdict: {verdict}){stale_tag}"
                )

    if found_runs:
        lines.append("Existing runs:")
        lines.extend(found_runs[:10])
    else:
        lines.append("Existing runs: none")

    print("\n".join(lines))
    return 0


def _build_templates(
    project_name: str,
    track: str,
    today: str,
    recheck_default: str,
    repo_scan: Optional[Dict[str, Any]],
) -> Dict[str, str]:
    repo_section = ""
    if repo_scan is not None:
        manifests_str = ", ".join(repo_scan["manifests"]) or "(none detected)"
        tree_str = "\n".join(repo_scan["tree_depth_2"][:60]) or "(empty)"
        repo_section = (
            "\n## Existing Repo Scan (Read-Only)\n"
            f"- **Path:** `{repo_scan['path']}`\n"
            f"- **Detected Manifests:** {manifests_str}\n\n"
            "```text\n" + tree_str + "\n```\n"
        )

    if track == "research":
        return {
            "01-BRIEF.md": (
                f"# Research Brief — {project_name}\n\n"
                f"- **Created:** {today}\n"
                "- **Track:** `research`\n"
                f"- **Mode:** {'Brownfield (existing repo)' if repo_scan else 'Greenfield (new study)'}\n\n"
                "## Falsifiable Hypothesis & Core Question\n"
                "TODO_FILL: State the exact testable claim and what evidence would prove it wrong.\n\n"
                "## Dataset, Splits & Leakage Risks\n"
                "TODO_FILL: Name dataset(s), license/terms, train/val/test split rules, and leakage or shortcut traps.\n\n"
                "## Target Venue, Primary Metric & Baseline\n"
                "TODO_FILL: Target conference/journal/poster, one locked primary metric, and simplest baseline to beat.\n\n"
                "## Compute Budget & Hardware Limits\n"
                "TODO_FILL: Laptop RAM/OS vs. Colab Pro / cloud GPU limits and max run budget per experiment.\n\n"
                "## Negative-Result Kill Criteria\n"
                "TODO_FILL: What early result tells you to pivot or stop instead of sinking weeks?\n\n"
                "## Active Flat-Rate AI Subscriptions\n"
                "TODO_FILL: List exact plans (e.g., ChatGPT Plus $20, Claude Pro/Code $20, Antigravity, Colab Pro, local llama.cpp).\n"
                + repo_section
            ),
            "02-RESEARCH.md": (
                f"# Live Literature & Prior-Code Check — {project_name}\n\n"
                f"- **checked_on:** {today}\n"
                "- **Track:** `research`\n"
                "- **Window:** Last 6–12 months + foundational baselines\n\n"
                "## Closest Papers, Benchmarks & Open-Source Code (arXiv / OpenAlex / Papers With Code / GitHub)\n"
                "TODO_FILL: Cite real papers and codebases (`https://...`) with dates, metrics, and license notes.\n\n"
                "## Known Benchmark Shortcuts, Leakage & Reproduction Issues (Reddit / HN / GitHub Issues)\n"
                "TODO_FILL: Document reported flaws, failed reproductions, or confounder warnings with direct URLs.\n\n"
                "## Verified Facts vs. Claims Needing Reproduction\n"
                "TODO_FILL: Separate verified results/code from unverified claims.\n"
            ),
            "02-VERDICT.md": (
                f"# Research Go / No-Go Verdict — {project_name}\n\n"
                "verdict: PENDING\n"
                f"checked_on: {today}\n\n"
                "*(Allowed final values for research track: `RUN_EXPERIMENTS`, `REPRODUCE_FIRST`, `PIVOT_HYPOTHESIS`, `SKIP`.)*\n\n"
                "## Why This Verdict\n"
                "TODO_FILL: Honest assessment of novelty, feasibility within compute budget, and validity risks.\n\n"
                "## Closest Existing Baseline / Work to Beat or Reproduce\n"
                "TODO_FILL: Name the exact baseline repo/paper and why you beat or reproduce it first.\n"
            ),
            "03-SUBSCRIPTION-PLAYBOOK.md": (
                f"# Subscription & Compute Playbook — {project_name}\n\n"
                f"recheck_after: {recheck_default}\n"
                f"checked_on: {today}\n\n"
                "## Role Routing Across Your Active Plans & Compute\n"
                "- **Planner / Theory / Critique:** TODO_FILL (plan + model + why)\n"
                "- **Experiment Coder (Daily Builder):** TODO_FILL (plan + model + why)\n"
                "- **Independent Reviewer / Validity Auditor:** TODO_FILL (different model family)\n"
                "- **Literature Search & Paper Drafting:** TODO_FILL\n"
                "- **Heavy Compute (Colab Pro / Cloud GPU vs. Local):** TODO_FILL\n\n"
                "## Quota-Saving & Compute-Budget Rules\n"
                "TODO_FILL: Keep smoke tests tiny on CPU/laptop; batch real GPU runs; keep `results.tsv` compact.\n\n"
                "## Honest Subscription / Compute Advice (Keep vs. Swap vs. Add)\n"
                "TODO_FILL: State whether current plans and compute suffice, or name one concrete change that pays off.\n\n"
                "## Cross-App Handoff Prompt\n"
                "TODO_FILL: Short copy-paste prompt for moving cleanly between tools.\n"
            ),
            "04-PLAN.md": (
                f"# Frozen-Eval Experiment Plan — {project_name}\n\n"
                f"- **Created:** {today}\n"
                "- **Track:** `research`\n"
                "frozen_files: TODO_FILL\n\n"
                "*(List comma-separated read-only data/eval paths above, e.g. `frozen_files: src/prepare.py, src/eval.py, data/splits/`.)*\n\n"
                "## Classical / Simple Baseline First\n"
                "TODO_FILL: Define the simplest non-hype baseline run before any complex model or ablation.\n\n"
                "## Experiment Budget & Git-Ratchet Rules\n"
                "TODO_FILL: Fixed wall-clock/step cap per run, locked primary metric, keep/revert rules using `results.tsv`.\n\n"
                "## Validity, Seeds & Shortcut Checks\n"
                "TODO_FILL: Seed count, leakage assertions, and confounder checks required before any claim.\n\n"
                "## DO NOT BUILD IN V1\n"
                "TODO_FILL: Cut premature UI wrappers, multi-GPU infra, or unvalidated extra ablations.\n\n"
                "## Verification Strategy\n"
                "TODO_FILL: Exact smoke/unit test commands proving data pipeline and metric code are leak-free.\n"
            ),
            "tasks.json": "[]\n",
        }

    return {
        "01-BRIEF.md": (
            f"# Project Brief — {project_name}\n\n"
            f"- **Created:** {today}\n"
            "- **Track:** `engineering`\n"
            f"- **Mode:** {'Brownfield (existing repo)' if repo_scan else 'Greenfield (new project)'}\n\n"
            "## Problem & Target User\n"
            "TODO_FILL: Who has this exact pain point and how do they deal with it today?\n\n"
            "## Smallest Real v1 Core\n"
            "TODO_FILL: List the 3–5 must-have outcomes that prove v1 works.\n\n"
            "## Explicit Non-Goals (Cut for Later)\n"
            "TODO_FILL: List features intentionally excluded from v1.\n\n"
            "## Hardware, Time & Budget Limits\n"
            "TODO_FILL: Laptop RAM/OS, weekly hours, deployment budget.\n\n"
            "## Active Flat-Rate AI Subscriptions & Free/Local Compute\n"
            "TODO_FILL: List exact plans (e.g., ChatGPT Plus $20, Claude Pro/Code $20, Antigravity, Colab Pro, local llama.cpp) and quota pain points.\n"
            + repo_section
        ),
        "02-RESEARCH.md": (
            f"# Live Field Research — {project_name}\n\n"
            f"- **checked_on:** {today}\n"
            "- **Track:** `engineering`\n"
            "- **Window:** Last 6 months + enduring production evidence\n\n"
            "## Existing Tools, Repos, SaaS & Papers\n"
            "TODO_FILL: Link real GitHub repos, open-source tools, SaaS alternatives, or papers (`https://...`).\n\n"
            "## Community Experience (Reddit / Hacker News / GitHub Issues)\n"
            "TODO_FILL: Summarize what practitioners report works in production vs breaks/disappoints, with direct URLs and dates.\n\n"
            "## Verified Facts vs. Dev Opinions\n"
            "TODO_FILL: Separate measured facts/docs from anecdotal opinions.\n"
        ),
        "02-VERDICT.md": (
            f"# Go / No-Go Verdict — {project_name}\n\n"
            "verdict: PENDING\n"
            f"checked_on: {today}\n\n"
            "*(Allowed final values for engineering track: `BUILD`, `FORK_OR_WRAP`, `SHRINK_SCOPE`, `SKIP`.)*\n\n"
            "## Why This Verdict\n"
            "TODO_FILL: Direct, honest assessment of whether building from scratch is worth it.\n\n"
            "## Strongest Alternative If Not Building From Scratch\n"
            "TODO_FILL: Name the top fork/wrap/buy option and why you beat or adopt it.\n"
        ),
        "03-SUBSCRIPTION-PLAYBOOK.md": (
            f"# Subscription-First AI Playbook — {project_name}\n\n"
            f"recheck_after: {recheck_default}\n"
            f"checked_on: {today}\n\n"
            "## Role Routing Across Your Active Plans\n"
            "- **Planner / Architect:** TODO_FILL (plan + model + why)\n"
            "- **Daily Builder:** TODO_FILL (plan + model + why)\n"
            "- **Independent Reviewer (different family):** TODO_FILL (plan + model + why)\n"
            "- **Heavy Compute / Tests / Local:** TODO_FILL\n\n"
            "## Quota-Saving Rules\n"
            "TODO_FILL: How to avoid burning 5-hour or weekly caps on trivial edits.\n\n"
            "## Honest Subscription Advice (Keep vs. Swap vs. Add)\n"
            "TODO_FILL: State whether current plans are enough, or name one specific change that actually pays off.\n\n"
            "## Cross-App Handoff Prompt\n"
            "TODO_FILL: Short copy-paste prompt for moving cleanly between tools.\n"
        ),
        "04-PLAN.md": (
            f"# Anti-Bloat Build Plan — {project_name}\n\n"
            f"- **Created:** {today}\n"
            "- **Track:** `engineering`\n\n"
            "## Right-Sized Architecture\n"
            "TODO_FILL: Simplest production-ready stack and folder layout that fits real scale.\n\n"
            "## Key Trade-Offs (ADRs)\n"
            "TODO_FILL: Only real decisions (options weighed, choice, reason, when to revisit).\n\n"
            "## DO NOT BUILD IN V1\n"
            "TODO_FILL: Hard stop list to prevent AI agents from adding bloat.\n\n"
            "## Verification Strategy\n"
            "TODO_FILL: Exact automated tests/smoke checks proving v1 works.\n"
        ),
        "tasks.json": "[]\n",
    }


def cmd_init(
    slug: str,
    name: Optional[str],
    track: str,
    runs_dir: Path,
    repo_path: Optional[Path],
) -> int:
    if track not in VALID_TRACKS:
        raise ValueError(f"Unsupported track '{track}'. Choose engineering or research.")
    safe_slug = slugify(slug)
    now_utc = utc_now()
    today = now_utc.date().isoformat()
    recheck_default = (now_utc.date() + datetime.timedelta(days=45)).isoformat()
    project_name = name.strip() if name else safe_slug.replace("-", " ").title()

    repo_scan: Optional[Dict[str, Any]] = None
    if repo_path is not None:
        repo_scan = scan_repo_summary(repo_path)

    slug_dir = safe_resolve_within(runs_dir, safe_slug)
    run_dir = safe_resolve_within(slug_dir, today)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "skills").mkdir(exist_ok=True)

    templates = _build_templates(project_name, track, today, recheck_default, repo_scan)
    written: List[str] = []
    for filename, content in templates.items():
        target = safe_resolve_within(run_dir, filename)
        target.write_text(content, encoding="utf-8")
        written.append(filename)

    meta = {
        "slug": safe_slug,
        "project_name": project_name,
        "track": track,
        "created_at": now_utc.isoformat(),
        "recheck_after": recheck_default,
        "repo_scan": repo_scan,
    }
    (run_dir / "run_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "initialized",
                "slug": safe_slug,
                "project_name": project_name,
                "track": track,
                "run_dir": str(run_dir),
                "created_files": written + ["run_meta.json", "skills/"],
            },
            indent=2,
        )
    )
    return 0


def _price_per_1m(raw_val: Any) -> Optional[float]:
    if raw_val is None or raw_val == "":
        return None
    try:
        num = float(raw_val)
    except (TypeError, ValueError):
        return None
    if num < 0:
        return None
    return round(num * 1_000_000.0, 4)


def _normalize_openrouter_models(payload: Dict[str, Any], retrieved_at: str) -> Dict[str, Any]:
    records: List[Dict[str, Any]] = []
    for item in payload.get("data", []):
        if not isinstance(item, dict) or not item.get("id"):
            continue
        pricing = item.get("pricing") or {}
        records.append(
            {
                "id": str(item["id"]),
                "name": str(item.get("name") or item["id"]),
                "context_length": item.get("context_length"),
                "prompt_per_1m_usd": _price_per_1m(pricing.get("prompt")),
                "completion_per_1m_usd": _price_per_1m(pricing.get("completion")),
            }
        )
    return {
        "source": OPENROUTER_MODELS_URL,
        "retrieved_at": retrieved_at,
        "count": len(records),
        "models": records,
    }


def cmd_models(
    query: Optional[str],
    limit: int,
    free_only: bool,
    offline: bool,
    cache_path: Path,
) -> int:
    warning: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    source_used = "live"

    if not offline:
        try:
            req = urllib.request.Request(
                OPENROUTER_MODELS_URL,
                headers={"User-Agent": f"crucible-cli/{VERSION}"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            data = _normalize_openrouter_models(raw, utc_now().isoformat())
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            warning = f"Live fetch failed ({exc}); fell back to local cache."
            source_used = "cache_fallback"
    else:
        source_used = "cache_offline"

    if data is None:
        if not cache_path.is_file():
            err = {
                "error": "No cached model list available.",
                "cache_path": str(cache_path),
                "warning": warning,
            }
            print(json.dumps(err, indent=2), file=sys.stderr)
            return 1
        data = json.loads(cache_path.read_text(encoding="utf-8"))

    models = list(data.get("models", []))
    if query:
        q = query.lower()
        models = [m for m in models if q in m.get("id", "").lower() or q in m.get("name", "").lower()]
    if free_only:
        models = [
            m
            for m in models
            if m.get("prompt_per_1m_usd") == 0.0 and m.get("completion_per_1m_usd") == 0.0
        ]

    out: Dict[str, Any] = {
        "source_used": source_used,
        "retrieved_at": data.get("retrieved_at"),
        "total_matching": len(models),
        "models": models[: max(0, limit)],
        "note": (
            "OpenRouter lists API pricing only. Flat-rate subscriptions (ChatGPT Plus, Claude Pro/Code, "
            "Antigravity, Colab Pro, etc.) must be verified separately via live web search."
        ),
    }
    if warning:
        out["warning"] = warning
    print(json.dumps(out, indent=2))
    return 0


def cmd_validate(run_dir: Path, now_str: Optional[str]) -> int:
    report = validate_run_dir(run_dir, reference_now=parse_reference_date(now_str))
    print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


def cmd_export(run_dir: Path, output_dir: Path, allowed_parent: Optional[Path]) -> int:
    report = validate_run_dir(run_dir)
    if not report["valid"]:
        print(
            json.dumps(
                {
                    "status": "blocked",
                    "reason": "Validation failed — fix errors before exporting.",
                    "validation": report,
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1

    if allowed_parent is not None:
        resolved_parent = allowed_parent.resolve()
        resolved_out = output_dir.resolve()
        try:
            resolved_out.relative_to(resolved_parent)
        except ValueError as exc:
            raise PathTraversalSecurityError(
                f"Export output directory '{output_dir}' escapes allowed parent '{resolved_parent}'."
            ) from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    files = build_export_files(
        run_dir,
        track=report["track"],
        frozen_files=report["frozen_files"],
        parallel_waves=report["parallel_waves"],
    )
    written: List[str] = []

    for rel_path, content in files.items():
        target = safe_resolve_within(output_dir, rel_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(rel_path)

    skills_copied: List[str] = []
    skills_src = run_dir / "skills"
    if skills_src.is_dir():
        for src_file in sorted(skills_src.rglob("*")):
            if not src_file.is_file() or src_file.is_symlink() or src_file.name == ".DS_Store":
                continue
            rel_in_skills = src_file.relative_to(skills_src).as_posix()
            dest_rel = f".agents/skills/{rel_in_skills}"
            dest_path = safe_resolve_within(output_dir, dest_rel)
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            dest_path.write_text(src_file.read_text(encoding="utf-8"), encoding="utf-8")
            skills_copied.append(dest_rel)

    print(
        json.dumps(
            {
                "status": "exported",
                "track": report["track"],
                "output_dir": str(output_dir.resolve()),
                "files_written": len(written),
                "skills_copied": skills_copied,
                "frozen_files": report["frozen_files"],
                "parallel_waves": report["parallel_waves"],
                "warnings": report["warnings"],
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="crucible",
        description="Zero-dependency helper for the Crucible dual-track pre-build protocol.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check repo files, skill references, Python version, and UTC date.")

    p_boot = sub.add_parser("boot", help="Print real-clock sync, 6-month window, and existing runs.")
    p_boot.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)

    p_init = sub.add_parser("init", help="Create an isolated engineering or research run folder.")
    p_init.add_argument("slug", help="Short project slug (e.g. invoice-cli or mol-align-study).")
    p_init.add_argument("--name", default=None, help="Display name for the project.")
    p_init.add_argument(
        "--track",
        choices=sorted(VALID_TRACKS),
        default="engineering",
        help="Protocol track: engineering (default) or research.",
    )
    p_init.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    p_init.add_argument("--repo", type=Path, default=None, help="Optional existing repo path (read-only scan).")

    p_models = sub.add_parser("models", help="Fetch live OpenRouter API model list with local cache fallback.")
    p_models.add_argument("--query", default=None, help="Substring filter on model id or name.")
    p_models.add_argument("--limit", type=int, default=15)
    p_models.add_argument("--free-only", action="store_true")
    p_models.add_argument("--offline", action="store_true")
    p_models.add_argument("--cache-path", type=Path, default=DEFAULT_MODELS_CACHE)

    p_val = sub.add_parser("validate", help="Deterministically validate a Crucible run directory.")
    p_val.add_argument("run_dir", type=Path)
    p_val.add_argument("--now", default=None, help="Override today's date (YYYY-MM-DD) for tests.")

    p_exp = sub.add_parser("export", help="Validate and export a starter brain to target dir.")
    p_exp.add_argument("run_dir", type=Path)
    p_exp.add_argument("--output", type=Path, required=True)
    p_exp.add_argument("--allowed-parent", type=Path, default=None)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            return cmd_doctor()
        if args.command == "boot":
            return cmd_boot(args.runs_dir)
        if args.command == "init":
            return cmd_init(args.slug, args.name, args.track, args.runs_dir, args.repo)
        if args.command == "models":
            return cmd_models(args.query, args.limit, args.free_only, args.offline, args.cache_path)
        if args.command == "validate":
            return cmd_validate(args.run_dir, args.now)
        if args.command == "export":
            return cmd_export(args.run_dir, args.output, args.allowed_parent)
        parser.error(f"Unknown command: {args.command}")
        return 2
    except (PathTraversalSecurityError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
