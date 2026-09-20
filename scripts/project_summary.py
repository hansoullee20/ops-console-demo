#!/usr/bin/env python3
"""Compact read-only project state view."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from scripts.assumptions import load_assumptions, open_assumption_ids

SUMMARY_FIELDS = (
    "PROJECT",
    "FRAMEWORK_VERSION",
    "LIFECYCLE_STATUS",
    "VERSION_STATUS",
    "LATEST_GATE",
    "LATEST_GATE_OUTCOME",
    "PRIMARY_PROFILE",
    "SECONDARY_PROFILES",
    "CAPABILITIES",
    "OPEN_ASSUMPTIONS",
    "BLOCKERS",
    "NEXT_ACTION",
)


def _json_object(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _framework_version(root: Path) -> str | None:
    try:
        value = (root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value or None


def _latest_gate(gates: Any) -> tuple[str | None, str | None]:
    if not isinstance(gates, dict):
        return None, None
    candidates: list[tuple[str, str, str]] = []
    for gate, record in gates.items():
        if not isinstance(gate, str) or not isinstance(record, dict):
            continue
        outcome = record.get("outcome")
        if not isinstance(outcome, str) or not outcome:
            continue
        recorded = record.get("recorded_at")
        recorded_key = recorded if isinstance(recorded, str) else ""
        candidates.append((recorded_key, gate, outcome))
    if not candidates:
        return None, None
    _, gate, outcome = sorted(candidates)[-1]
    return gate, outcome


def build_summary(root: Path) -> dict[str, Any]:
    root = Path(root).resolve()
    runtime = root / ".project"
    state = _json_object(runtime / "project.json")
    framework = _framework_version(root)

    if state is None:
        return {
            "PROJECT": None,
            "FRAMEWORK_VERSION": framework,
            "LIFECYCLE_STATUS": "UNINITIALIZED",
            "VERSION_STATUS": None,
            "LATEST_GATE": None,
            "LATEST_GATE_OUTCOME": None,
            "PRIMARY_PROFILE": None,
            "SECONDARY_PROFILES": None,
            "CAPABILITIES": None,
            "OPEN_ASSUMPTIONS": [],
            "BLOCKERS": None,
            "NEXT_ACTION": "DEFINE_PROJECT",
        }

    project = state.get("project") if isinstance(state.get("project"), dict) else {}
    latest_gate, latest_outcome = _latest_gate(state.get("gates"))

    assumptions_path = runtime / "assumptions.json"
    if assumptions_path.exists():
        try:
            open_assumptions: list[str] | None = open_assumption_ids(
                load_assumptions(assumptions_path, require_nonempty=False)
            )
        except ValueError:
            open_assumptions = None
    else:
        open_assumptions = []

    blockers = state.get("blockers")
    if not isinstance(blockers, list):
        blockers = None

    secondary = project.get("secondary_profiles")
    if not isinstance(secondary, list):
        secondary = None
    capabilities = project.get("capabilities")
    if not isinstance(capabilities, list):
        capabilities = None

    return {
        "PROJECT": project.get("name") if isinstance(project.get("name"), str) else None,
        "FRAMEWORK_VERSION": framework,
        "LIFECYCLE_STATUS": project.get("status") if isinstance(project.get("status"), str) else None,
        "VERSION_STATUS": project.get("version_status") if isinstance(project.get("version_status"), str) else None,
        "LATEST_GATE": latest_gate,
        "LATEST_GATE_OUTCOME": latest_outcome,
        "PRIMARY_PROFILE": project.get("primary_profile") if isinstance(project.get("primary_profile"), str) else None,
        "SECONDARY_PROFILES": secondary,
        "CAPABILITIES": capabilities,
        "OPEN_ASSUMPTIONS": open_assumptions,
        "BLOCKERS": blockers,
        "NEXT_ACTION": state.get("next_action") if isinstance(state.get("next_action"), str) else None,
    }


def _text_value(value: Any) -> str:
    if value is None:
        return "UNAVAILABLE"
    if isinstance(value, list):
        return ",".join(str(item) for item in value) if value else "NONE"
    return str(value)


def summary_main(argv: list[str] | None = None, *, project_root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show a compact read-only project state summary.")
    parser.add_argument("--json", action="store_true", help="emit deterministic machine-readable JSON")
    args = parser.parse_args(argv)

    root = Path(project_root or Path(__file__).resolve().parents[1]).resolve()
    summary = build_summary(root)
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        for field in SUMMARY_FIELDS:
            print(f"{field}={_text_value(summary.get(field))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(summary_main())
