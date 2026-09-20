#!/usr/bin/env python3
"""Plan and apply evidence-preserving imports into a template-derived project."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.workspace_safety import inspect_execution_boundary

PLAN_VERSION = 1
DEFAULT_TARGET_IMPORT_ROOT = "archive/pre_template_source"
EXCLUDED_COMPONENTS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "node_modules",
}
SAFE_ENV_NAMES = {".env.example", ".env.sample", ".env.template"}
SUSPICIOUS_EXACT = {
    ".env",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    "credentials.json",
    "credential.json",
    "secrets.json",
    "secret.json",
    "service-account.json",
    "service_account.json",
}


class MigrationError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def _git_value(root: Path, *args: str) -> str | None:
    proc = _run(["git", *args], cwd=root)
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _nul_list(proc: subprocess.CompletedProcess[str]) -> list[str]:
    if proc.returncode != 0 or not proc.stdout:
        return []
    return sorted(x for x in proc.stdout.split("\0") if x)


def _relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_target_import_root(value: str) -> str:
    pure = PurePosixPath(value)
    if pure.is_absolute() or not pure.parts or any(part in {"", ".", ".."} for part in pure.parts):
        raise ValueError("target import root must be a non-empty relative path without '.' or '..'")
    if re.match(r"^[A-Za-z]:", value):
        raise ValueError("target import root must not contain a drive prefix")
    return pure.as_posix()


def exclusion_root(rel: str) -> str | None:
    parts = PurePosixPath(rel).parts
    for index, part in enumerate(parts):
        if part in EXCLUDED_COMPONENTS:
            return PurePosixPath(*parts[: index + 1]).as_posix() + "/"
    return None


def is_suspicious_path(rel: str) -> bool:
    name = PurePosixPath(rel).name.lower()
    if name in SAFE_ENV_NAMES:
        return False
    if name in SUSPICIOUS_EXACT:
        return True
    if name.startswith(".env."):
        return True
    if name.endswith(".key"):
        return True
    if name.endswith(".pem") and "private" in name:
        return True
    if name.startswith("credentials") and name.endswith(".json"):
        return True
    if name.startswith("secrets") and name.endswith(".json"):
        return True
    return False


def _file_record(path: Path, rel: str) -> dict[str, Any]:
    return {"path": rel, "size": path.stat().st_size, "sha256": sha256_file(path)}


def _fingerprint(files: list[dict[str, Any]]) -> str:
    stable = [{"path": f["path"], "size": f["size"], "sha256": f["sha256"]} for f in files]
    return sha256_bytes(canonical_bytes(stable))


def _directory_git_root(source: Path) -> Path | None:
    top = _git_value(source, "rev-parse", "--show-toplevel")
    if not top:
        return None
    resolved = Path(top).resolve()
    return resolved if resolved == source.resolve() else None


def inventory_directory(source: Path) -> dict[str, Any]:
    source = source.resolve()
    git_root = _directory_git_root(source)
    files: list[dict[str, Any]] = []
    excluded: set[str] = set()
    blockers: list[str] = []
    untracked: list[str] = []
    discovered = 0
    git_head = None
    dirty_state = None

    if git_root is not None:
        tracked_proc = _run(["git", "ls-files", "-z"], cwd=source)
        if tracked_proc.returncode != 0:
            blockers.append("Git tracked-file inventory failed")
            tracked = []
        else:
            tracked = _nul_list(tracked_proc)
        untracked = _nul_list(_run(["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=source))
        git_head = _git_value(source, "rev-parse", "HEAD")
        status = _run(["git", "status", "--porcelain=v1", "--untracked-files=normal"], cwd=source)
        dirty_state = "DIRTY" if status.returncode == 0 and status.stdout else "CLEAN" if status.returncode == 0 else "UNRESOLVED"
        for rel in tracked:
            candidate = source / rel
            discovered += 1
            excluded_root = exclusion_root(rel)
            if excluded_root:
                excluded.add(excluded_root)
                continue
            if candidate.is_symlink():
                blockers.append(f"unsafe symlink source entry: {rel}")
                continue
            try:
                mode = candidate.stat().st_mode
            except FileNotFoundError:
                blockers.append(f"tracked source file missing from worktree: {rel}")
                continue
            if not stat.S_ISREG(mode):
                blockers.append(f"unsupported source entry type: {rel}")
                continue
            files.append(_file_record(candidate, PurePosixPath(rel).as_posix()))
    else:
        for root, dirs, names in os.walk(source, topdown=True, followlinks=False):
            root_path = Path(root)
            kept_dirs: list[str] = []
            for dirname in sorted(dirs):
                candidate = root_path / dirname
                rel = candidate.relative_to(source).as_posix()
                excluded_root = exclusion_root(rel)
                if excluded_root:
                    excluded.add(excluded_root)
                    continue
                if candidate.is_symlink():
                    blockers.append(f"unsafe symlink source entry: {rel}")
                    continue
                kept_dirs.append(dirname)
            dirs[:] = kept_dirs
            for name in sorted(names):
                candidate = root_path / name
                rel = candidate.relative_to(source).as_posix()
                discovered += 1
                excluded_root = exclusion_root(rel)
                if excluded_root:
                    excluded.add(excluded_root)
                    continue
                if candidate.is_symlink():
                    blockers.append(f"unsafe symlink source entry: {rel}")
                    continue
                try:
                    mode = candidate.stat().st_mode
                except FileNotFoundError:
                    blockers.append(f"source entry disappeared during inventory: {rel}")
                    continue
                if not stat.S_ISREG(mode):
                    blockers.append(f"unsupported source entry type: {rel}")
                    continue
                files.append(_file_record(candidate, rel))

    files.sort(key=lambda item: item["path"])
    suspicious = sorted(f["path"] for f in files if is_suspicious_path(f["path"]))
    return {
        "source_type": "directory",
        "files": files,
        "files_discovered": discovered,
        "excluded_paths": sorted(excluded),
        "untracked_files": untracked,
        "suspicious_paths": suspicious,
        "blockers": sorted(set(blockers)),
        "source_git_root": str(git_root) if git_root else None,
        "source_git_head": git_head,
        "source_dirty_state": dirty_state,
        "source_sha256": _fingerprint(files),
        "total_included_bytes": sum(f["size"] for f in files),
    }


def _safe_zip_path(name: str) -> str:
    if "\\" in name:
        raise MigrationError(f"ZIP entry uses ambiguous backslash path: {name}")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        raise MigrationError(f"ZIP entry is absolute: {name}")
    pure = PurePosixPath(name)
    if pure.is_absolute() or any(part == ".." for part in pure.parts):
        raise MigrationError(f"ZIP entry escapes staging root: {name}")
    parts = [part for part in pure.parts if part not in {"", "."}]
    if not parts:
        return ""
    return PurePosixPath(*parts).as_posix()


def _zip_entry_kind(info: zipfile.ZipInfo) -> str:
    if info.is_dir():
        return "directory"
    mode = (info.external_attr >> 16) & 0xFFFF
    kind = stat.S_IFMT(mode) if mode else 0
    if kind in {0, stat.S_IFREG}:
        return "file"
    if kind == stat.S_IFDIR:
        return "directory"
    return "unsafe"


def inventory_zip(source: Path) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    excluded: set[str] = set()
    blockers: list[str] = []
    seen: set[str] = set()
    discovered = 0
    try:
        archive = zipfile.ZipFile(source)
    except (zipfile.BadZipFile, OSError) as exc:
        return {
            "source_type": "zip",
            "files": [],
            "files_discovered": 0,
            "excluded_paths": [],
            "untracked_files": [],
            "suspicious_paths": [],
            "blockers": [f"invalid ZIP archive: {exc}"],
            "source_git_root": None,
            "source_git_head": None,
            "source_dirty_state": None,
            "source_sha256": sha256_file(source) if source.exists() and source.is_file() else None,
            "total_included_bytes": 0,
        }

    with archive:
        for info in archive.infolist():
            try:
                rel = _safe_zip_path(info.filename)
            except MigrationError as exc:
                blockers.append(str(exc))
                continue
            if not rel:
                continue
            kind = _zip_entry_kind(info)
            if kind == "directory":
                continue
            discovered += 1
            if rel in seen:
                blockers.append(f"duplicate ZIP entry: {rel}")
                continue
            seen.add(rel)
            if kind == "unsafe":
                blockers.append(f"unsafe ZIP special/symlink-like entry: {rel}")
                continue
            excluded_root = exclusion_root(rel)
            if excluded_root:
                excluded.add(excluded_root)
                continue
            try:
                data = archive.read(info)
            except (RuntimeError, OSError, zipfile.BadZipFile) as exc:
                blockers.append(f"cannot read ZIP entry {rel}: {exc}")
                continue
            files.append({"path": rel, "size": len(data), "sha256": sha256_bytes(data)})

    files.sort(key=lambda item: item["path"])
    suspicious = sorted(f["path"] for f in files if is_suspicious_path(f["path"]))
    return {
        "source_type": "zip",
        "files": files,
        "files_discovered": discovered,
        "excluded_paths": sorted(excluded),
        "untracked_files": [],
        "suspicious_paths": suspicious,
        "blockers": sorted(set(blockers)),
        "source_git_root": None,
        "source_git_head": None,
        "source_dirty_state": None,
        "source_sha256": sha256_file(source),
        "total_included_bytes": sum(f["size"] for f in files),
    }


def inventory_source(source: Path) -> dict[str, Any]:
    if source.is_dir():
        return inventory_directory(source)
    if source.is_file() and source.suffix.lower() == ".zip":
        return inventory_zip(source)
    raise MigrationError("source must be a directory or .zip archive")


def destination_identity(destination_root: Path) -> dict[str, Any]:
    root = destination_root.resolve()
    boundary = inspect_execution_boundary(root, current_path=root)
    version_path = root / "VERSION"
    return {
        "project_root": str(root),
        "head_sha": boundary.get("HEAD_SHA"),
        "origin": boundary.get("ORIGIN"),
        "framework_version": version_path.read_text(encoding="utf-8").strip() if version_path.exists() else None,
        "execution_boundary": boundary.get("EXECUTION_BOUNDARY"),
    }


def _plan_hash(plan: dict[str, Any]) -> str:
    body = {key: value for key, value in plan.items() if key != "PLAN_HASH"}
    return sha256_bytes(canonical_bytes(body))


def build_plan(
    source: Path,
    destination_root: Path,
    *,
    target_import_root: str = DEFAULT_TARGET_IMPORT_ROOT,
) -> dict[str, Any]:
    source = source.expanduser().resolve()
    destination_root = destination_root.expanduser().resolve()
    target_import_root = validate_target_import_root(target_import_root)
    if not source.exists():
        raise MigrationError(f"source does not exist: {source}")

    inv = inventory_source(source)
    dest = destination_identity(destination_root)
    blockers = list(inv["blockers"])
    if dest["execution_boundary"] != "SAFE":
        blockers.append(f"destination execution boundary is {dest['execution_boundary']}")

    if source == destination_root or _relative_to(source, destination_root) or _relative_to(destination_root, source):
        blockers.append("source and destination paths overlap")

    target = destination_root / target_import_root
    collisions = [target_import_root] if target.exists() else []
    if collisions:
        blockers.append("target import root already exists")
    if inv["suspicious_paths"]:
        blockers.append("suspicious secret-risk paths would be included; exclude them and regenerate the plan")

    plan: dict[str, Any] = {
        "PLAN_VERSION": PLAN_VERSION,
        "CREATED_AT": now_iso(),
        "SOURCE_TYPE": inv["source_type"],
        "SOURCE_RESOLVED_PATH": str(source),
        "SOURCE_SHA256": inv["source_sha256"],
        "SOURCE_GIT_ROOT": inv["source_git_root"],
        "SOURCE_GIT_HEAD": inv["source_git_head"],
        "SOURCE_DIRTY_STATE": inv["source_dirty_state"],
        "DESTINATION_PROJECT_ROOT": dest["project_root"],
        "DESTINATION_HEAD_SHA": dest["head_sha"],
        "DESTINATION_ORIGIN": dest["origin"],
        "FRAMEWORK_VERSION": dest["framework_version"],
        "FILES_DISCOVERED": inv["files_discovered"],
        "FILES_INCLUDED": len(inv["files"]),
        "FILES_EXCLUDED": len(inv["excluded_paths"]),
        "UNTRACKED_FILES": inv["untracked_files"],
        "SUSPICIOUS_PATHS": inv["suspicious_paths"],
        "TOTAL_INCLUDED_BYTES": inv["total_included_bytes"],
        "TARGET_IMPORT_ROOT": target_import_root,
        "COLLISIONS": collisions,
        "BLOCKERS": sorted(set(blockers)),
        "FILES": inv["files"],
        "EXCLUDED_PATHS": inv["excluded_paths"],
        "PLAN_STATUS": "BLOCKED" if blockers else "READY_TO_APPLY",
    }
    stable_id_source = {key: value for key, value in plan.items() if key not in {"CREATED_AT"}}
    plan["PLAN_ID"] = sha256_bytes(canonical_bytes(stable_id_source))[:16]
    plan["PLAN_HASH"] = _plan_hash(plan)
    return plan


def default_plan_path(plan: dict[str, Any], destination_root: Path) -> Path:
    return destination_root / ".project" / "migrations" / "plans" / f"{plan['PLAN_ID']}.json"


def write_plan(plan: dict[str, Any], path: Path) -> Path:
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_plan(path: Path) -> dict[str, Any]:
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MigrationError(f"cannot read migration plan: {exc}") from exc
    if plan.get("PLAN_VERSION") != PLAN_VERSION:
        raise MigrationError(f"unsupported migration plan version: {plan.get('PLAN_VERSION')}")
    if plan.get("PLAN_HASH") != _plan_hash(plan):
        raise MigrationError("migration plan hash mismatch")
    return plan


def _current_inventory_for_plan(plan: dict[str, Any]) -> dict[str, Any]:
    source = Path(plan["SOURCE_RESOLVED_PATH"])
    return inventory_source(source)


def _assert_source_unchanged(plan: dict[str, Any]) -> dict[str, Any]:
    inv = _current_inventory_for_plan(plan)
    if inv["source_sha256"] != plan.get("SOURCE_SHA256"):
        raise MigrationError("source changed materially after PLAN")
    if inv["source_git_head"] != plan.get("SOURCE_GIT_HEAD"):
        raise MigrationError("source Git HEAD changed after PLAN")
    if inv["untracked_files"] != plan.get("UNTRACKED_FILES", []):
        raise MigrationError("source untracked-file inventory changed after PLAN")
    current_files = [{"path": f["path"], "size": f["size"], "sha256": f["sha256"]} for f in inv["files"]]
    planned_files = [{"path": f["path"], "size": f["size"], "sha256": f["sha256"]} for f in plan.get("FILES", [])]
    if current_files != planned_files:
        raise MigrationError("source file inventory changed after PLAN")
    if inv["suspicious_paths"]:
        raise MigrationError("source now contains suspicious included paths")
    if inv["blockers"]:
        raise MigrationError("source is no longer safe to stage: " + "; ".join(inv["blockers"]))
    return inv


def _stage_directory(source: Path, stage: Path, files: list[dict[str, Any]]) -> None:
    for item in files:
        src = source / item["path"]
        dst = stage / item["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _stage_zip(source: Path, stage: Path, files: list[dict[str, Any]]) -> None:
    wanted = {item["path"] for item in files}
    with zipfile.ZipFile(source) as archive:
        by_path: dict[str, zipfile.ZipInfo] = {}
        for info in archive.infolist():
            try:
                rel = _safe_zip_path(info.filename)
            except MigrationError:
                continue
            if rel in wanted and _zip_entry_kind(info) == "file":
                by_path[rel] = info
        if set(by_path) != wanted:
            raise MigrationError("ZIP staging inventory does not match approved plan")
        for item in files:
            dst = stage / item["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(by_path[item["path"]], "r") as src, dst.open("wb") as out:
                shutil.copyfileobj(src, out)


def _verify_tree(root: Path, files: list[dict[str, Any]]) -> list[dict[str, Any]]:
    verified: list[dict[str, Any]] = []
    planned_paths = {item["path"] for item in files}
    actual_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and not path.is_symlink()
    }
    if actual_paths != planned_paths:
        extra = sorted(actual_paths - planned_paths)
        missing = sorted(planned_paths - actual_paths)
        raise MigrationError(f"staged/copied file set mismatch; extra={extra}, missing={missing}")
    for item in files:
        path = root / item["path"]
        digest = sha256_file(path)
        if digest != item["sha256"] or path.stat().st_size != item["size"]:
            raise MigrationError(f"integrity verification failed for {item['path']}")
        verified.append({"path": item["path"], "sha256": digest, "size": item["size"]})
    return verified


def apply_plan(plan_path: Path, destination_root: Path) -> Path:
    plan = load_plan(plan_path)
    destination_root = destination_root.expanduser().resolve()
    if str(destination_root) != plan.get("DESTINATION_PROJECT_ROOT"):
        raise MigrationError("plan belongs to a different destination project")
    if plan.get("PLAN_STATUS") != "READY_TO_APPLY":
        raise MigrationError("plan is not READY_TO_APPLY")

    dest = destination_identity(destination_root)
    if dest["execution_boundary"] != "SAFE":
        raise MigrationError(f"destination execution boundary is {dest['execution_boundary']}")
    if dest["head_sha"] != plan.get("DESTINATION_HEAD_SHA") or dest["origin"] != plan.get("DESTINATION_ORIGIN"):
        raise MigrationError("destination identity changed after PLAN")
    if dest["framework_version"] != plan.get("FRAMEWORK_VERSION"):
        raise MigrationError("destination framework version changed after PLAN")

    target_rel = validate_target_import_root(plan["TARGET_IMPORT_ROOT"])
    target = destination_root / target_rel
    if target.exists():
        raise MigrationError("destination target import root already exists")

    _assert_source_unchanged(plan)
    source = Path(plan["SOURCE_RESOLVED_PATH"])
    files = plan["FILES"]
    target_created = False
    provenance_path: Path | None = None
    temp_record: Path | None = None

    try:
        with tempfile.TemporaryDirectory(prefix="project-migration-stage-") as tmp:
            stage = Path(tmp) / "payload"
            stage.mkdir()
            if plan["SOURCE_TYPE"] == "directory":
                _stage_directory(source, stage, files)
            elif plan["SOURCE_TYPE"] == "zip":
                _stage_zip(source, stage, files)
            else:
                raise MigrationError(f"unsupported source type: {plan['SOURCE_TYPE']}")
            _verify_tree(stage, files)

            target.parent.mkdir(parents=True, exist_ok=True)
            target_created = True
            shutil.copytree(stage, target)
            verified = _verify_tree(target, files)

        records_dir = destination_root / ".project" / "migrations" / "records"
        records_dir.mkdir(parents=True, exist_ok=True)
        timestamp = now_iso()
        safe_time = timestamp.replace(":", "").replace("+", "_")
        provenance_path = records_dir / f"{safe_time}-{plan['PLAN_ID']}.json"
        provenance = {
            "framework_version": plan.get("FRAMEWORK_VERSION"),
            "destination_project_root": plan.get("DESTINATION_PROJECT_ROOT"),
            "destination_head_sha": plan.get("DESTINATION_HEAD_SHA"),
            "destination_origin": plan.get("DESTINATION_ORIGIN"),
            "migration_timestamp": timestamp,
            "source_type": plan.get("SOURCE_TYPE"),
            "source_resolved_path": plan.get("SOURCE_RESOLVED_PATH"),
            "source_sha256": plan.get("SOURCE_SHA256"),
            "source_git_sha": plan.get("SOURCE_GIT_HEAD"),
            "plan_id": plan.get("PLAN_ID"),
            "plan_hash": plan.get("PLAN_HASH"),
            "file_count": len(verified),
            "files": verified,
            "excluded_paths": plan.get("EXCLUDED_PATHS", []),
            "target_import_root": target_rel,
            "result_status": "SUCCESS",
        }
        temp_record = provenance_path.with_suffix(".tmp")
        temp_record.write_text(json.dumps(provenance, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        temp_record.replace(provenance_path)
        return provenance_path
    except Exception:
        if temp_record is not None and temp_record.exists():
            temp_record.unlink()
        if provenance_path is not None and provenance_path.exists():
            provenance_path.unlink()
        if target_created and target.exists():
            shutil.rmtree(target)
        parent = target.parent
        while parent != destination_root and parent.exists():
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
        raise


def print_plan_summary(plan: dict[str, Any], path: Path) -> None:
    print(f"PLAN_PATH={path}")
    for key in [
        "PLAN_ID",
        "PLAN_STATUS",
        "SOURCE_TYPE",
        "SOURCE_RESOLVED_PATH",
        "SOURCE_SHA256",
        "SOURCE_GIT_HEAD",
        "SOURCE_DIRTY_STATE",
        "DESTINATION_PROJECT_ROOT",
        "DESTINATION_HEAD_SHA",
        "FRAMEWORK_VERSION",
        "FILES_DISCOVERED",
        "FILES_INCLUDED",
        "FILES_EXCLUDED",
        "TOTAL_INCLUDED_BYTES",
        "TARGET_IMPORT_ROOT",
    ]:
        value = plan.get(key)
        print(f"{key}={'UNAVAILABLE' if value is None else value}")
    print(f"UNTRACKED_FILES={len(plan.get('UNTRACKED_FILES', []))}")
    print(f"SUSPICIOUS_PATHS={len(plan.get('SUSPICIOUS_PATHS', []))}")
    print(f"COLLISIONS={len(plan.get('COLLISIONS', []))}")
    print(f"BLOCKERS={len(plan.get('BLOCKERS', []))}")
    for blocker in plan.get("BLOCKERS", []):
        print(f"BLOCKER={blocker}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Safely plan or apply import of an existing project.")
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="inventory source and write a reviewable migration plan")
    plan.add_argument("--source", required=True)
    plan.add_argument("--output", help="plan JSON path; defaults under .project/migrations/plans/")
    plan.add_argument("--target-import-root", default=DEFAULT_TARGET_IMPORT_ROOT)
    apply = sub.add_parser("apply", help="apply one previously generated migration plan")
    apply.add_argument("--plan", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "plan":
            plan = build_plan(Path(args.source), ROOT, target_import_root=args.target_import_root)
            output = Path(args.output).expanduser() if args.output else default_plan_path(plan, ROOT)
            path = write_plan(plan, output)
            print_plan_summary(plan, path)
            return 0 if plan["PLAN_STATUS"] == "READY_TO_APPLY" else 3
        if args.command == "apply":
            provenance = apply_plan(Path(args.plan).expanduser().resolve(), ROOT)
            print("MIGRATION_RESULT=SUCCESS")
            print(f"PROVENANCE={provenance}")
            return 0
        return 2
    except (MigrationError, ValueError, OSError) as exc:
        print(f"MIGRATION_STOP={exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
