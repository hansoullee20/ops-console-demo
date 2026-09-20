#!/usr/bin/env python3
"""Disposable end-to-end smoke test for migration PLAN/APPLY."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import migrate_project


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True, check=True)
    return proc.stdout.strip()


def init_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init")
    git(path, "config", "user.email", "smoke@example.com")
    git(path, "config", "user.name", "Migration Smoke")
    (path / "VERSION").write_text("0.3.3-alpha.1\n", encoding="utf-8")
    (path / "base.txt").write_text("destination\n", encoding="utf-8")
    git(path, "add", "VERSION", "base.txt")
    git(path, "commit", "-m", "destination baseline")


def main() -> int:
    if shutil.which("git") is None:
        raise RuntimeError("Git is required for migration smoke test")

    with tempfile.TemporaryDirectory(prefix="project-migration-smoke-") as tmp:
        root = Path(tmp)
        destination = root / "destination"
        source = root / "source"
        init_repo(destination)
        source.mkdir()
        (source / "README.md").write_text("legacy source\n", encoding="utf-8")
        binary = b"\x00\x01\xffmigration\x10"
        (source / "payload.bin").write_bytes(binary)
        (source / "node_modules").mkdir()
        (source / "node_modules" / "ignored.js").write_text("generated", encoding="utf-8")

        plan = migrate_project.build_plan(source, destination)
        assert plan["PLAN_STATUS"] == "READY_TO_APPLY", plan["BLOCKERS"]
        assert "node_modules/" in plan["EXCLUDED_PATHS"]
        plan_path = root / "migration-plan.json"
        migrate_project.write_plan(plan, plan_path)

        provenance_path = migrate_project.apply_plan(plan_path, destination)
        target = destination / "archive" / "pre_template_source"
        assert (target / "README.md").read_text(encoding="utf-8") == "legacy source\n"
        assert (target / "payload.bin").read_bytes() == binary
        assert not (target / "node_modules").exists()

        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        assert provenance["result_status"] == "SUCCESS"
        assert provenance["file_count"] == 2
        payload_record = next(item for item in provenance["files"] if item["path"] == "payload.bin")
        planned_record = next(item for item in plan["FILES"] if item["path"] == "payload.bin")
        assert payload_record["sha256"] == planned_record["sha256"]

    print("Migration smoke test OK: PLAN -> staging -> APPLY -> SHA256/provenance verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
