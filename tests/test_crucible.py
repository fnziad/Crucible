"""Offline unit & security tests for Crucible (engineering + research tracks)."""

from __future__ import annotations

import datetime
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools import crucible as cr  # noqa: E402


def _capture_main(argv: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cr.main(argv)
    return code, out.getvalue(), err.getvalue()


def _populate_valid_engineering_run(
    run_dir: Path, verdict: str = "BUILD", recheck_after: str = "2099-01-01"
) -> None:
    (run_dir / "01-BRIEF.md").write_text(
        "# Brief\n\n## Problem\nFreelancers lose receipts.\n"
        "## Subscriptions\nChatGPT Plus ($20) and Claude Pro ($20).\n",
        encoding="utf-8",
    )
    (run_dir / "02-RESEARCH.md").write_text(
        "# Research\n\n- Repo: https://github.com/example/existing-tool (2026-11)\n"
        "- Reddit: https://www.reddit.com/r/ExperiencedDevs/comments/example/ (2026-12)\n",
        encoding="utf-8",
    )
    (run_dir / "02-VERDICT.md").write_text(
        f"# Verdict\n\nverdict: {verdict}\n\nClear gap for a lean CLI.\n",
        encoding="utf-8",
    )
    (run_dir / "03-SUBSCRIPTION-PLAYBOOK.md").write_text(
        f"# Playbook\n\nrecheck_after: {recheck_after}\n\n- Planner: ChatGPT Plus\n- Builder: Claude Code\n",
        encoding="utf-8",
    )
    (run_dir / "04-PLAN.md").write_text(
        "# Plan\n\nModular Python CLI with SQLite.\n\n## DO NOT BUILD IN V1\n- Mobile app\n",
        encoding="utf-8",
    )
    tasks = [
        {
            "task_id": "TASK-01",
            "title": "Create DB layer",
            "owner_subscription": "Claude Pro ($20)",
            "reviewer_subscription": "ChatGPT Plus ($20)",
            "dependencies": [],
            "permitted_scope": ["src/db/", "tests/test_db.py"],
            "acceptance_criteria": ["Schema initializes cleanly"],
            "verification_commands": ["python3 -m unittest tests/test_db.py"],
        },
        {
            "task_id": "TASK-02",
            "title": "Build CLI parser",
            "owner_subscription": "Claude Pro ($20)",
            "reviewer_subscription": "ChatGPT Plus ($20)",
            "dependencies": ["TASK-01"],
            "permitted_scope": ["src/cli.py", "tests/test_cli.py"],
            "acceptance_criteria": ["CLI handles add/list"],
            "verification_commands": ["python3 -m unittest tests/test_cli.py"],
        },
    ]
    (run_dir / "tasks.json").write_text(json.dumps(tasks, indent=2), encoding="utf-8")


def _populate_valid_research_run(
    run_dir: Path,
    verdict: str = "RUN_EXPERIMENTS",
    frozen_line: str = "frozen_files: src/prepare.py, src/eval.py, data/splits/",
    task_scope: list[str] | None = None,
    recheck_after: str = "2099-01-01",
) -> None:
    (run_dir / "01-BRIEF.md").write_text(
        "# Research Brief\n\n## Hypothesis\nRegularized LoRA improves generalization on fixed splits.\n"
        "## Compute\nColab Pro + 8 GB Mac for smoke tests.\n",
        encoding="utf-8",
    )
    (run_dir / "02-RESEARCH.md").write_text(
        "# Literature\n\n- Paper: https://arxiv.org/abs/2501.00001 (2026-08)\n"
        "- Repo: https://github.com/karpathy/autoresearch (2026-10)\n",
        encoding="utf-8",
    )
    (run_dir / "02-VERDICT.md").write_text(
        f"# Verdict\n\nverdict: {verdict}\n\nClear gap after baseline check.\n",
        encoding="utf-8",
    )
    (run_dir / "03-SUBSCRIPTION-PLAYBOOK.md").write_text(
        f"# Playbook\n\nrecheck_after: {recheck_after}\n\n- Compute: Colab Pro\n",
        encoding="utf-8",
    )
    (run_dir / "04-PLAN.md").write_text(
        f"# Experiment Plan\n\n{frozen_line}\n\n## Classical Baseline First\nRun ridge baseline.\n",
        encoding="utf-8",
    )
    tasks = [
        {
            "task_id": "EXP-01",
            "title": "Run classical baseline and log to results.tsv",
            "owner_subscription": "Claude Pro ($20)",
            "reviewer_subscription": "ChatGPT Plus ($20)",
            "dependencies": [],
            "permitted_scope": task_scope if task_scope is not None else ["src/train.py", "tests/test_smoke.py"],
            "acceptance_criteria": ["Smoke test passes on CPU", "Baseline logged in results.tsv"],
            "verification_commands": ["python3 -m unittest tests/test_smoke.py"],
        }
    ]
    (run_dir / "tasks.json").write_text(json.dumps(tasks, indent=2), encoding="utf-8")


class TestCrucible(unittest.TestCase):
    def test_01_doctor_and_real_clock_boot(self) -> None:
        code, out, _ = _capture_main(["doctor"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["status"], "healthy")
        self.assertTrue(payload["checks"][".agents/skills/crucible/references/00-spark-ideas.md"])
        today_iso = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        self.assertEqual(payload["utc_date"], today_iso)
        self.assertNotEqual(payload["utc_date"], "2026-11-11")

        with tempfile.TemporaryDirectory() as tmp:
            bcode, bout, _ = _capture_main(["boot", "--runs-dir", tmp])
            self.assertEqual(bcode, 0)
            self.assertIn(today_iso, bout)
            self.assertIn("engineering | research", bout)
            self.assertIn("Gate 0 Spark", bout)

    def test_02_init_engineering_and_readonly_repo_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_repo = root / "sample_repo"
            (fake_repo / "src").mkdir(parents=True)
            (fake_repo / "src" / "main.py").write_text("print('hi')\n", encoding="utf-8")
            (fake_repo / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
            (fake_repo / ".git").mkdir()
            (fake_repo / ".git" / "config").write_text("", encoding="utf-8")

            code, out, _ = _capture_main(
                [
                    "init",
                    "Invoice Tool",
                    "--name",
                    "Invoice Tool",
                    "--track",
                    "engineering",
                    "--runs-dir",
                    str(root / "runs"),
                    "--repo",
                    str(fake_repo),
                ]
            )
            self.assertEqual(code, 0)
            run_dir = Path(json.loads(out)["run_dir"])
            brief = (run_dir / "01-BRIEF.md").read_text(encoding="utf-8")
            self.assertIn("pyproject.toml", brief)
            self.assertIn("src/main.py", brief)
            self.assertNotIn(".git/config", brief)
            self.assertFalse((fake_repo / "AGENTS.md").exists())

    def test_03_init_research_generates_research_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = _capture_main(
                ["init", "mol-align", "--name", "MolAlign Study", "--track", "research", "--runs-dir", tmp]
            )
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertEqual(data["track"], "research")
            run_dir = Path(data["run_dir"])
            self.assertIn("Falsifiable Hypothesis", (run_dir / "01-BRIEF.md").read_text(encoding="utf-8"))
            self.assertIn("RUN_EXPERIMENTS", (run_dir / "02-VERDICT.md").read_text(encoding="utf-8"))
            self.assertIn("frozen_files:", (run_dir / "04-PLAN.md").read_text(encoding="utf-8"))
            self.assertIn("Colab Pro", (run_dir / "03-SUBSCRIPTION-PLAYBOOK.md").read_text(encoding="utf-8"))

    def test_04_validate_blocks_pending_skip_wrong_track_urls_and_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_dir = Path(tmp) / "runs"
            _, out, _ = _capture_main(["init", "raw-eng", "--runs-dir", str(runs_dir)])
            run_dir = Path(json.loads(out)["run_dir"])
            rep = cr.validate_run_dir(run_dir)
            self.assertFalse(rep["valid"])
            joined = " ".join(rep["errors"])
            self.assertIn("PENDING", joined)
            self.assertIn("https://", joined)
            self.assertIn("TODO_FILL", joined)

            _populate_valid_engineering_run(run_dir, verdict="SKIP")
            self.assertIn("SKIP", " ".join(cr.validate_run_dir(run_dir)["errors"]))

            _populate_valid_engineering_run(run_dir, verdict="RUN_EXPERIMENTS")
            self.assertIn("Invalid verdict 'RUN_EXPERIMENTS'", " ".join(cr.validate_run_dir(run_dir)["errors"]))

            # Wrong-track verdict on research run (BUILD should be rejected)
            _, rout, _ = _capture_main(["init", "raw-res", "--track", "research", "--runs-dir", str(runs_dir)])
            rdir = Path(json.loads(rout)["run_dir"])
            _populate_valid_research_run(rdir, verdict="BUILD")
            self.assertIn("Invalid verdict 'BUILD'", " ".join(cr.validate_run_dir(rdir)["errors"]))

            _populate_valid_engineering_run(run_dir, verdict="BUILD")
            (run_dir / "02-RESEARCH.md").write_text("# Research\nOnly one https://example.com\n", encoding="utf-8")
            self.assertIn("at least 2 distinct https://", " ".join(cr.validate_run_dir(run_dir)["errors"]))

    def test_05_detect_dependency_cycles_and_unknown_deps(self) -> None:
        self.assertTrue(cr.detect_dependency_cycles([{"task_id": "A", "dependencies": ["A"]}]))
        multi = [
            {"task_id": "A", "dependencies": ["B"]},
            {"task_id": "B", "dependencies": ["C"]},
            {"task_id": "C", "dependencies": ["A"]},
        ]
        self.assertTrue(cr.detect_dependency_cycles(multi))
        self.assertEqual(
            cr.detect_dependency_cycles([{"task_id": "A", "dependencies": ["MISSING"]}]),
            [["A", "UNKNOWN_DEP:MISSING"]],
        )

    def test_06_parallel_waves_respect_nested_scope_overlap(self) -> None:
        tasks = [
            {"task_id": "T1", "dependencies": [], "permitted_scope": ["src/api/"]},
            {"task_id": "T2", "dependencies": [], "permitted_scope": ["src/api/routes.py"]},
            {"task_id": "T3", "dependencies": [], "permitted_scope": ["src/ui/"]},
            {"task_id": "T4", "dependencies": ["T1", "T2"], "permitted_scope": ["tests/"]},
        ]
        self.assertEqual(cr.compute_parallel_waves(tasks), [["T1", "T3"], ["T2"], ["T4"]])

    def test_07_research_frozen_eval_guard_blocks_missing_and_overlaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, out, _ = _capture_main(["init", "bio-study", "--track", "research", "--runs-dir", tmp])
            rdir = Path(json.loads(out)["run_dir"])

            # Missing frozen_files
            _populate_valid_research_run(rdir, frozen_line="")
            rep_missing = cr.validate_run_dir(rdir)
            self.assertFalse(rep_missing["valid"])
            self.assertIn("frozen_files", " ".join(rep_missing["errors"]))

            # Task directly touches eval.py
            _populate_valid_research_run(rdir, task_scope=["src/eval.py"])
            rep_direct = cr.validate_run_dir(rdir)
            self.assertFalse(rep_direct["valid"])
            self.assertIn("Frozen-eval violation", " ".join(rep_direct["errors"]))

            # Task uses broad root scope "."
            _populate_valid_research_run(rdir, task_scope=["."])
            rep_root = cr.validate_run_dir(rdir)
            self.assertFalse(rep_root["valid"])
            self.assertIn("Frozen-eval violation", " ".join(rep_root["errors"]))

            # Task touches child inside frozen directory data/splits/
            _populate_valid_research_run(rdir, task_scope=["data/splits/val.csv"])
            rep_nested = cr.validate_run_dir(rdir)
            self.assertFalse(rep_nested["valid"])
            self.assertIn("Frozen-eval violation", " ".join(rep_nested["errors"]))

    def test_08_freshness_warning_on_expired_recheck_after(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, out, _ = _capture_main(["init", "fresh-check", "--runs-dir", tmp])
            run_dir = Path(json.loads(out)["run_dir"])
            _populate_valid_engineering_run(run_dir, verdict="BUILD", recheck_after="2026-10-01")

            stale = cr.validate_run_dir(
                run_dir, reference_now=datetime.datetime(2026, 12, 21, tzinfo=datetime.timezone.utc)
            )
            self.assertTrue(stale["valid"])
            self.assertTrue(any("expired" in w for w in stale["warnings"]))

            fresh = cr.validate_run_dir(
                run_dir, reference_now=datetime.datetime(2026, 9, 15, tzinfo=datetime.timezone.utc)
            )
            self.assertTrue(fresh["valid"])
            self.assertEqual(fresh["warnings"], [])

    def test_09_path_traversal_and_allowed_parent_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            for bad in ["../escape.txt", "/etc/passwd", "a\\b.txt", "", "sub/../../escape"]:
                with self.assertRaises(cr.PathTraversalSecurityError):
                    cr.safe_resolve_within(base, bad)

            _, out, _ = _capture_main(["init", "safe-export", "--runs-dir", str(Path(tmp) / "runs")])
            run_dir = Path(json.loads(out)["run_dir"])
            _populate_valid_engineering_run(run_dir, verdict="BUILD")

            allowed_parent = Path(tmp) / "allowed"
            allowed_parent.mkdir()
            outside = Path(tmp) / "outside"
            code, _, err = _capture_main(
                ["export", str(run_dir), "--output", str(outside), "--allowed-parent", str(allowed_parent)]
            )
            self.assertEqual(code, 1)
            self.assertIn("escapes allowed parent", err)

    def test_10_end_to_end_engineering_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, out, _ = _capture_main(["init", "receipt-cli", "--name", "Receipt CLI", "--runs-dir", str(root / "runs")])
            run_dir = Path(json.loads(out)["run_dir"])
            _populate_valid_engineering_run(run_dir, verdict="SHRINK_SCOPE")

            skill_dir = run_dir / "skills" / "receipt-testing"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("---\nname: receipt-testing\n---\nRun unittest.\n", encoding="utf-8")

            export_dir = root / "target_app"
            ecode, eout, _ = _capture_main(["export", str(run_dir), "--output", str(export_dir)])
            self.assertEqual(ecode, 0)
            self.assertEqual(json.loads(eout)["status"], "exported")

            agents = (export_dir / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Think before coding", agents)
            self.assertIn("Simplicity first", agents)
            self.assertIn("Surgical changes", agents)
            self.assertIn("Goal-driven checks", agents)
            self.assertFalse((export_dir / "results.tsv").exists())
            self.assertTrue((export_dir / ".agents/skills/receipt-testing/SKILL.md").is_file())
            self.assertTrue((export_dir / "docs/tasks/TASK-01.md").is_file())

    def test_11_end_to_end_research_export_with_custom_skill_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, out, _ = _capture_main(
                ["init", "lora-study", "--name", "LoRA Study", "--track", "research", "--runs-dir", str(root / "runs")]
            )
            run_dir = Path(json.loads(out)["run_dir"])
            _populate_valid_research_run(run_dir, verdict="REPRODUCE_FIRST")

            # Custom skill overriding default experiment-ratchet + adding a domain skill
            override_dir = run_dir / "skills" / "experiment-ratchet"
            override_dir.mkdir(parents=True)
            (override_dir / "SKILL.md").write_text("CUSTOM_RATCHET_RULE\n", encoding="utf-8")
            domain_dir = run_dir / "skills" / "bio-qc"
            domain_dir.mkdir(parents=True)
            (domain_dir / "SKILL.md").write_text("---\nname: bio-qc\n---\nCheck SMILES validity.\n", encoding="utf-8")

            export_dir = root / "target_research"
            ecode, eout, _ = _capture_main(["export", str(run_dir), "--output", str(export_dir)])
            self.assertEqual(ecode, 0)
            payload = json.loads(eout)
            self.assertEqual(payload["track"], "research")
            self.assertEqual(payload["frozen_files"], ["src/prepare.py", "src/eval.py", "data/splits/"])

            agents = (export_dir / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Frozen-Eval Lock", agents)
            self.assertIn("src/eval.py", agents)
            self.assertTrue((export_dir / "results.tsv").is_file())
            self.assertTrue((export_dir / ".licenses/DATA_AND_API_TERMS.md").is_file())
            self.assertTrue((export_dir / ".agents/skills/paper-writing-integrity/SKILL.md").is_file())
            self.assertTrue((export_dir / ".agents/skills/bio-qc/SKILL.md").is_file())
            self.assertEqual(
                (export_dir / ".agents/skills/experiment-ratchet/SKILL.md").read_text(encoding="utf-8"),
                "CUSTOM_RATCHET_RULE\n",
            )


if __name__ == "__main__":
    unittest.main()
