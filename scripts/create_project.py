#!/usr/bin/env python3
"""Safely create a new private repository from project-operating-template.

This command deliberately separates remote creation from cloning so the clone
always goes to an explicit, preflighted neutral workspace.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from workspace_safety import assert_neutral_workspace, assert_project_root_isolated

DEFAULT_TEMPLATE = "hansoullee20/project-operating-template"


def run(cmd: list[str], *, cwd: Path | None = None, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        capture_output=capture,
        check=True,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Create an isolated project repository from the canonical template.")
    p.add_argument("--repo", required=True, help="target GitHub repository, e.g. OWNER/PROJECT")
    p.add_argument("--workspace", required=True, help="neutral local parent directory for the clone")
    p.add_argument("--template", default=DEFAULT_TEMPLATE, help="template repository")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if "/" not in args.repo or args.repo.endswith("/"):
        print("Error: --repo must be OWNER/PROJECT.", file=sys.stderr)
        return 2

    if shutil.which("gh") is None:
        print("Error: GitHub CLI (gh) is not installed or not on PATH.", file=sys.stderr)
        return 2

    workspace = Path(args.workspace).expanduser()
    workspace.mkdir(parents=True, exist_ok=True)

    try:
        workspace = assert_neutral_workspace(workspace)
    except RuntimeError as exc:
        print(f"SAFETY STOP: {exc}", file=sys.stderr)
        return 3

    project_name = args.repo.rsplit("/", 1)[1]
    destination = (workspace / project_name).resolve()

    if destination.exists():
        print(f"SAFETY STOP: destination already exists: {destination}", file=sys.stderr)
        return 3

    print(f"Neutral workspace: {workspace}")
    print(f"Target repository: {args.repo}")
    print(f"Clone destination: {destination}")

    try:
        run(["gh", "auth", "status"])
        run(["gh", "repo", "create", args.repo, "--template", args.template, "--private"])
        run(["gh", "repo", "clone", args.repo, str(destination)])

        assert_project_root_isolated(destination)

        top = run(
            ["git", "-C", str(destination), "rev-parse", "--show-toplevel"],
            capture=True,
        ).stdout.strip()
        if Path(top).resolve() != destination:
            raise RuntimeError(f"clone identity mismatch: Git top-level is {top}, expected {destination}")

        repo_meta = run(
            ["gh", "repo", "view", args.repo, "--json", "nameWithOwner,visibility"],
            capture=True,
        )
        meta = json.loads(repo_meta.stdout)
        if meta.get("nameWithOwner") != args.repo:
            raise RuntimeError(f"GitHub identity mismatch: {meta.get('nameWithOwner')} != {args.repo}")
        if str(meta.get("visibility", "")).upper() != "PRIVATE":
            raise RuntimeError(f"repository visibility is {meta.get('visibility')}, expected PRIVATE")

        status = run(
            [sys.executable, str(destination / "start.py"), "status"],
            cwd=destination,
            capture=True,
        )
        required = ["project.status = UNINITIALIZED", "next_action = DEFINE_PROJECT"]
        missing = [line for line in required if line not in status.stdout]
        if missing:
            raise RuntimeError("fresh template state verification failed: " + ", ".join(missing))

    except (subprocess.CalledProcessError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Creation/verification failed: {exc}", file=sys.stderr)
        print("No source-project files should be copied until this is resolved.", file=sys.stderr)
        print(f"If remote creation succeeded, inspect {args.repo} before retrying; this tool will not delete it automatically.", file=sys.stderr)
        return 4

    print("")
    print("Project creation verified.")
    print(f"cd {destination}")
    print("python3 start.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
