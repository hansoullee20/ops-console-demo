#!/usr/bin/env python3
"""Project Operating Template entry point.

Run `python start.py` in a fresh project created from this template.
"""
from __future__ import annotations

import sys
from pathlib import Path

from scripts.project_setup import main as project_main
from scripts.project_summary import summary_main
from scripts.workspace_safety import environment_main


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "environment":
        return environment_main(args[1:], project_root=Path(__file__).resolve().parent)
    if args and args[0] == "summary":
        return summary_main(args[1:], project_root=Path(__file__).resolve().parent)
    return project_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
