#!/usr/bin/env python3
"""Validation helpers for structured G0 assumptions."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ASSUMPTION_STATUSES = ("OPEN", "CONFIRMED", "REFUTED", "SUPERSEDED")
REQUIRED_FIELDS = ("id", "statement", "evidence_required", "resolve_by_gate", "status")
OPTIONAL_FIELDS = ("owner", "evidence_refs", "resolution")


def validate_assumptions(data: Any, *, require_nonempty: bool = True) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("assumptions artifact must be a JSON object")
    assumptions = data.get("assumptions")
    if not isinstance(assumptions, list):
        raise ValueError("assumptions must be a JSON array")
    if require_nonempty and not assumptions:
        raise ValueError("assumptions must contain at least one assumption")

    seen: set[str] = set()
    for index, item in enumerate(assumptions, 1):
        if not isinstance(item, dict):
            raise ValueError(f"assumption #{index} must be a JSON object")
        for field in REQUIRED_FIELDS:
            value = item.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"assumption #{index} field {field} must be a non-empty string")
        assumption_id = item["id"].strip()
        if assumption_id in seen:
            raise ValueError(f"duplicate assumption id: {assumption_id}")
        seen.add(assumption_id)

        status = item["status"].strip().upper()
        if status not in ASSUMPTION_STATUSES:
            raise ValueError(
                f"assumption {assumption_id} status must be one of: {', '.join(ASSUMPTION_STATUSES)}"
            )

        if "owner" in item and item["owner"] is not None and not isinstance(item["owner"], str):
            raise ValueError(f"assumption {assumption_id} optional field owner must be a string")
        if "resolution" in item and item["resolution"] is not None and not isinstance(item["resolution"], str):
            raise ValueError(f"assumption {assumption_id} optional field resolution must be a string")
        if "evidence_refs" in item:
            refs = item["evidence_refs"]
            if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
                raise ValueError(f"assumption {assumption_id} optional field evidence_refs must be an array of strings")
    return data


def load_assumptions(path: Path, *, require_nonempty: bool = True) -> dict[str, Any]:
    if not path.exists():
        raise ValueError(f"assumptions artifact does not exist: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"assumptions artifact is not valid JSON: {exc}") from exc
    return validate_assumptions(data, require_nonempty=require_nonempty)


def open_assumption_ids(data: dict[str, Any]) -> list[str]:
    validate_assumptions(data, require_nonempty=False)
    return sorted(
        item["id"].strip()
        for item in data["assumptions"]
        if item["status"].strip().upper() == "OPEN"
    )
