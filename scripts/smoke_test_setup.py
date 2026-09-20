#!/usr/bin/env python3
"""End-to-end smoke test for the project setup controller."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        [sys.executable, "start.py", *args],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"command failed: python start.py {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="project-template-smoke-") as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(
            ROOT,
            repo,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "project.json"),
        )

        runtime_state = repo / ".project" / "project.json"
        if runtime_state.exists():
            runtime_state.unlink()

        answers = {
            "goal": "Build a small example application",
            "problem": "Demonstrate the project bootstrap flow",
            "user": "Template maintainer",
            "first_useful_result": "A validated setup that reaches pre-pilot",
            "constraints": "No third-party Python dependencies",
            "existing_assets": "This template repository",
            "success": "The state machine reaches PRE_PILOT without skipping required artifacts",
            "unknowns": "None for this smoke test"
        }
        answers_path = repo / "smoke-answers.json"
        answers_path.write_text(json.dumps(answers), encoding="utf-8")

        run(repo, "init", "--answers", str(answers_path), "--name", "smoke-project")
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "PREPLANNING"

        report = repo / ".project" / "research" / "PREPLANNING_REPORT.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("# Pre-planning Research\n\nStatus: COMPLETE\n\nSmoke-test evidence.\n", encoding="utf-8")
        run(repo, "advance")
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "MDP"

        mdp = repo / ".project" / "MDP.md"
        mdp.write_text(
            mdp.read_text(encoding="utf-8").replace("Status: DRAFT", "Status: COMPLETE"),
            encoding="utf-8",
        )
        run(repo, "advance")
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "G0"

        gate = repo / ".project" / "gates" / "G0.md"
        gate.parent.mkdir(parents=True, exist_ok=True)
        gate.write_text("# G0\n\nOutcome: READY\n", encoding="utf-8")
        run(repo, "advance")
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "CLASSIFICATION"

        classification = {
            "primary_profile": "application",
            "secondary_profiles": [],
            "capabilities": ["frontend"]
        }
        classification_path = repo / "smoke-classification.json"
        classification_path.write_text(json.dumps(classification), encoding="utf-8")
        run(repo, "classify", "--answers", str(classification_path))
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "DESIGN"

        for relative in [
            ".project/PROJECT_CHARTER.md",
            ".project/ROOM_PLAN.md",
            ".project/TESTING_PLAN.md",
            ".project/security/S0_SECURITY_CONTEXT.md",
        ]:
            artifact = repo / relative
            artifact.write_text(
                artifact.read_text(encoding="utf-8").replace("Status: DRAFT", "Status: COMPLETE"),
                encoding="utf-8",
            )
        run(repo, "advance")
        state = json.loads(runtime_state.read_text(encoding="utf-8"))
        assert state["project"]["status"] == "PRE_PILOT"
        assert state["next_action"] == "PLAN_PILOT_AND_RUN_G1"
        assert (repo / ".project" / "NEXT.md").exists()

    print("Project setup smoke test OK: UNINITIALIZED -> PREPLANNING -> MDP -> G0 -> CLASSIFICATION -> DESIGN -> PRE_PILOT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
