#!/usr/bin/env python3
"""Git-aware execution-boundary checks for project creation and local operations."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def git_marker(path: Path) -> Path:
    return path / ".git"


def find_git_boundary(path: Path, *, include_self: bool = True) -> Path | None:
    """Return the nearest path at/above path that contains Git metadata."""
    resolved = Path(path).expanduser().resolve()
    candidates = [resolved, *resolved.parents] if include_self else list(resolved.parents)
    for candidate in candidates:
        if git_marker(candidate).exists():
            return candidate
    return None


def _run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def _git_value(path: Path, *args: str) -> tuple[str | None, bool]:
    proc = _run(["git", *args], cwd=path)
    if proc.returncode != 0:
        return None, False
    return proc.stdout.strip(), True


def _absolute_git_path(value: str | None, root: Path) -> str | None:
    if not value:
        return None
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    return str(candidate.resolve())


def _git_marker_kind(root: Path) -> str:
    marker = git_marker(root)
    if marker.is_dir():
        return "DIRECTORY"
    if marker.is_file():
        return "GITFILE"
    return "NONE"


def inspect_execution_boundary(
    project_root: Path,
    *,
    current_path: Path | None = None,
    network: bool = False,
) -> dict[str, Any]:
    """Inspect local execution context without mutating project or Git state."""
    root = Path(project_root).expanduser().resolve()
    current = Path(current_path or Path.cwd()).expanduser().resolve()
    git_executable = shutil.which("git")
    gh_executable = shutil.which("gh")

    info: dict[str, Any] = {
        "PROJECT_ROOT": str(root),
        "CURRENT_PATH": str(current),
        "GIT_TOPLEVEL": None,
        "GIT_DIR": None,
        "GIT_COMMON_DIR": None,
        "INSIDE_WORK_TREE": None,
        "SUPERPROJECT": None,
        "BRANCH": None,
        "HEAD_SHA": None,
        "ORIGIN": None,
        "WORKTREE_DIRTY": None,
        "PYTHON_VERSION": sys.version.split()[0],
        "GIT_AVAILABLE": git_executable is not None,
        "GH_AVAILABLE": gh_executable is not None,
        "FILESYSTEM_WRITABLE": root.exists() and os.access(root, os.W_OK),
        "EXECUTION_BOUNDARY": "UNRESOLVED",
        "GIT_MARKER": _git_marker_kind(root),
    }

    if git_executable is None or not root.exists():
        if git_executable is not None and root.exists():
            info["EXECUTION_BOUNDARY"] = "NOT_A_GIT_PROJECT"
        return _with_network_status(info, root, network)

    inside, inside_ok = _git_value(root, "rev-parse", "--is-inside-work-tree")
    toplevel, top_ok = _git_value(root, "rev-parse", "--show-toplevel")
    if not inside_ok or inside != "true" or not top_ok or not toplevel:
        info["INSIDE_WORK_TREE"] = False if inside_ok else None
        info["EXECUTION_BOUNDARY"] = "NOT_A_GIT_PROJECT"
        return _with_network_status(info, root, network)

    top = Path(toplevel).resolve()
    info["GIT_TOPLEVEL"] = str(top)
    info["INSIDE_WORK_TREE"] = True

    git_dir, git_dir_ok = _git_value(root, "rev-parse", "--git-dir")
    common_dir, common_ok = _git_value(root, "rev-parse", "--git-common-dir")
    superproject, super_ok = _git_value(root, "rev-parse", "--show-superproject-working-tree")
    branch, branch_ok = _git_value(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    head, head_ok = _git_value(root, "rev-parse", "HEAD")
    origin, origin_ok = _git_value(root, "config", "--get", "remote.origin.url")
    status = _run(["git", "status", "--porcelain=v1", "--untracked-files=normal"], cwd=root)

    info["GIT_DIR"] = _absolute_git_path(git_dir, root) if git_dir_ok else None
    info["GIT_COMMON_DIR"] = _absolute_git_path(common_dir, root) if common_ok else None
    info["SUPERPROJECT"] = str(Path(superproject).resolve()) if super_ok and superproject else None
    info["BRANCH"] = branch if branch_ok and branch else ("DETACHED" if head_ok else None)
    info["HEAD_SHA"] = head if head_ok and head else None
    info["ORIGIN"] = origin if origin_ok and origin else None
    info["WORKTREE_DIRTY"] = bool(status.stdout) if status.returncode == 0 else None

    outer = find_git_boundary(root, include_self=False)
    try:
        current.relative_to(root)
        current_within_project = True
    except ValueError:
        current_within_project = False

    if top != root or outer is not None or info["SUPERPROJECT"]:
        info["EXECUTION_BOUNDARY"] = "UNSAFE_NESTED_PROJECT"
    elif not current_within_project:
        info["EXECUTION_BOUNDARY"] = "UNRESOLVED"
    elif info["HEAD_SHA"] and info["GIT_DIR"] and info["GIT_COMMON_DIR"]:
        info["EXECUTION_BOUNDARY"] = "SAFE"
    else:
        info["EXECUTION_BOUNDARY"] = "UNRESOLVED"

    return _with_network_status(info, root, network)


def _with_network_status(info: dict[str, Any], root: Path, network: bool) -> dict[str, Any]:
    if not network:
        return info
    info["NETWORK_CHECK_REQUESTED"] = True
    info["GH_AUTHENTICATED"] = False
    info["NETWORK_EXECUTION_AVAILABLE"] = False
    if not info["GH_AVAILABLE"]:
        return info
    proc = _run(["gh", "auth", "status"], cwd=root if root.exists() else Path.cwd())
    info["GH_AUTHENTICATED"] = proc.returncode == 0
    info["NETWORK_EXECUTION_AVAILABLE"] = proc.returncode == 0
    return info


def assert_neutral_workspace(path: Path) -> Path:
    """Require a workspace that is outside every Git repository/worktree."""
    resolved = Path(path).expanduser().resolve()
    boundary = find_git_boundary(resolved, include_self=True)
    if boundary is not None:
        raise RuntimeError(
            f"workspace {resolved} is inside Git repository/worktree {boundary}; "
            "choose a neutral directory outside every project repository"
        )
    if shutil.which("git") is not None:
        top, ok = _git_value(resolved, "rev-parse", "--show-toplevel")
        if ok and top:
            raise RuntimeError(
                f"workspace {resolved} resolves inside Git repository/worktree {Path(top).resolve()}; "
                "choose a neutral directory outside every project repository"
            )
    return resolved


def assert_project_root_isolated(root: Path) -> Path:
    """Require a project root whose parent chain is not another Git repository/worktree."""
    resolved = Path(root).expanduser().resolve()
    outer = find_git_boundary(resolved, include_self=False)
    if outer is not None:
        raise RuntimeError(
            f"project root {resolved} is nested inside Git repository/worktree {outer}; "
            "template-derived projects must be independent unless nesting was explicitly authorized"
        )
    info = inspect_execution_boundary(resolved, current_path=resolved)
    if info["EXECUTION_BOUNDARY"] == "UNSAFE_NESTED_PROJECT":
        detail = info.get("SUPERPROJECT") or info.get("GIT_TOPLEVEL") or "another Git boundary"
        raise RuntimeError(
            f"project root {resolved} is nested inside Git repository/worktree {detail}; "
            "template-derived projects must be independent unless nesting was explicitly authorized"
        )
    return resolved


def _text_value(value: Any) -> str:
    if value is None:
        return "UNAVAILABLE"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def environment_main(
    argv: list[str] | None = None,
    *,
    project_root: Path | None = None,
    current_path: Path | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Inspect the local project execution boundary.")
    parser.add_argument("--json", action="store_true", help="emit deterministic machine-readable JSON")
    parser.add_argument("--network", action="store_true", help="also check optional GitHub CLI execution availability")
    args = parser.parse_args(argv)

    root = Path(project_root or Path(__file__).resolve().parents[1]).resolve()
    info = inspect_execution_boundary(root, current_path=current_path, network=args.network)
    if args.json:
        print(json.dumps(info, indent=2, sort_keys=True))
    else:
        ordered = [
            "PROJECT_ROOT",
            "CURRENT_PATH",
            "GIT_TOPLEVEL",
            "GIT_DIR",
            "GIT_COMMON_DIR",
            "INSIDE_WORK_TREE",
            "SUPERPROJECT",
            "BRANCH",
            "HEAD_SHA",
            "ORIGIN",
            "WORKTREE_DIRTY",
            "PYTHON_VERSION",
            "GIT_AVAILABLE",
            "GH_AVAILABLE",
            "FILESYSTEM_WRITABLE",
            "EXECUTION_BOUNDARY",
        ]
        if args.network:
            ordered += ["GH_AUTHENTICATED", "NETWORK_EXECUTION_AVAILABLE"]
        for key in ordered:
            print(f"{key}={_text_value(info.get(key))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(environment_main())
