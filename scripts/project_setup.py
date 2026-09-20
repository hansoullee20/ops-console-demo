#!/usr/bin/env python3
"""Zero-dependency project bootstrap and lifecycle handoff controller.

This script intentionally automates state and handoffs, not research or architectural
judgment. Those remain human/AI tasks governed by the framework documents.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.assumptions import load_assumptions
from scripts.workspace_safety import assert_project_root_isolated

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".project"
STATE_PATH = RUNTIME / "project.json"
INTAKE_JSON = RUNTIME / "intake.json"
INTAKE_MD = RUNTIME / "INTAKE.md"
NEXT_MD = RUNTIME / "NEXT.md"
ASSUMPTIONS_JSON = RUNTIME / "assumptions.json"
QUESTION_FILE = ROOT / "bootstrap" / "questions" / "universal.json"
VERSION_FILE = ROOT / "VERSION"

PROFILE_IDS = [
    "application",
    "knowledge-publication",
    "research-data-dashboard",
    "device-iot",
    "automation-service",
]

CAPABILITY_IDS = [
    "authentication",
    "authorization",
    "backend-api",
    "dashboard",
    "database",
    "evidence-verification",
    "file-upload",
    "frontend",
    "hardware-device-control",
    "machine-learning",
    "scheduled-jobs",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def framework_version() -> str:
    return VERSION_FILE.read_text(encoding="utf-8").strip()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_state() -> dict[str, Any] | None:
    return load_json(STATE_PATH) if STATE_PATH.exists() else None


def save_state(state: dict[str, Any], event: str | None = None) -> None:
    if event:
        state.setdefault("history", []).append({"at": now_iso(), "event": event})
    state["updated_at"] = now_iso()
    save_json(STATE_PATH, state)
    write_next(state)


def new_state(name: str) -> dict[str, Any]:
    return {
        "framework": {"name": "project-operating-template", "version": framework_version()},
        "project": {
            "name": name,
            "status": "PREPLANNING",
            "version_status": "CONCEPT",
            "primary_profile": None,
            "secondary_profiles": [],
            "capabilities": [],
        },
        "next_action": "RUN_PREPLANNING_RESEARCH",
        "research_cycle": 1,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "history": [{"at": now_iso(), "event": "PROJECT_INITIALIZED"}],
    }


def derive_name(goal: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", goal.lower())[:6]
    if words:
        return "-".join(words)
    return "new-project"


def question_spec() -> list[dict[str, Any]]:
    return load_json(QUESTION_FILE)["questions"]


def ask(prompt: str, required: bool) -> str:
    while True:
        value = input(f"\n{prompt}\n> ").strip()
        if value or not required:
            return value
        print("A response is required for this question.")


def collect_interactive_answers() -> dict[str, str]:
    print("\nPROJECT INITIALIZATION\n")
    print("Answer the minimum intake questions. You can refine these later during pre-planning.\n")
    answers: dict[str, str] = {}
    for q in question_spec():
        answers[q["id"]] = ask(q["prompt"], bool(q.get("required")))
    return answers


def validate_answers(raw: dict[str, Any]) -> dict[str, str]:
    spec = question_spec()
    answers: dict[str, str] = {}
    errors: list[str] = []
    for q in spec:
        value = raw.get(q["id"], "")
        if value is None:
            value = ""
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        value = value.strip()
        if q.get("required") and not value:
            errors.append(f"missing required answer: {q['id']}")
        answers[q["id"]] = value
    if errors:
        raise ValueError("; ".join(errors))
    return answers


def write_intake(answers: dict[str, str], name: str) -> None:
    save_json(INTAKE_JSON, {"project_name": name, "created_at": now_iso(), "answers": answers})
    lines = [f"# Project Intake — {name}", "", "Status: COMPLETE", ""]
    labels = {q["id"]: q["prompt"] for q in question_spec()}
    for key, value in answers.items():
        lines.extend([f"## {labels[key]}", "", value or "_Not specified._", ""])
    INTAKE_MD.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def create_preplanning_template(state: dict[str, Any]) -> None:
    p = state["project"]
    cycle = int(state.get("research_cycle", 1))
    report = RUNTIME / "research" / "PREPLANNING_REPORT.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        f"""# Pre-planning Research — {p['name']}

Status: DRAFT
Research cycle: {cycle}

Use `bootstrap/PREPLANNING_RESEARCH.md`. Research only findings that can materially affect the project.

## Problem / Goal Clarification


## Existing Solutions and Prior Art


## Reuse Opportunities


## Technical / Data / Operational Feasibility


## Standards / Regulatory / External Constraints


## Known Failure Modes and Risks


## Critical Unknowns


## Simplification Opportunities


## Candidate Minimum Demonstrable Project


## Sources / Evidence


## Project Implications


""",
        encoding="utf-8",
    )


def create_mdp_template(state: dict[str, Any]) -> None:
    p = state["project"]
    (RUNTIME / "MDP.md").write_text(
        f"""# Minimum Demonstrable Project — {p['name']}

Status: DRAFT

Use `pilot/MDP.md`. Define the smallest implementation that can test whether the project's central idea is worth pursuing.

## Objective


## Meaningful Input


## Core Mechanism / Operation


## Useful Output


## Success Measure


## Failure / Falsification Condition


## Explicitly Excluded Features


## Possible Expansion Paths


## Evidence Required at G2


""",
        encoding="utf-8",
    )


def next_instructions(state: dict[str, Any]) -> tuple[str, list[str]]:
    status = state["project"]["status"]
    if status == "PREPLANNING":
        return (
            "Run pre-planning research",
            [
                "Read `.project/INTAKE.md` and `bootstrap/PREPLANNING_RESEARCH.md`.",
                "Research only issues that can materially affect scope, feasibility, reuse, risk, architecture, or the pilot.",
                "Save the result to `.project/research/PREPLANNING_REPORT.md`.",
                "Include a line `Status: COMPLETE` when the report is ready for G0.",
                "Then run `python3 start.py advance`.",
            ],
        )
    if status == "MDP":
        return (
            "Define the Minimum Demonstrable Project",
            [
                "Complete `.project/MDP.md` using the intake and pre-planning evidence.",
                "Keep it to the smallest implementation that can test whether the central idea is worth pursuing.",
                "Define one meaningful input, one core mechanism, one useful output, a success measure, and a failure condition.",
                "Replace `Status: DRAFT` with `Status: COMPLETE`, then run `python3 start.py advance`.",
            ],
        )
    if status == "G0":
        return (
            "Evaluate G0 — Project Definition Gate",
            [
                "Read `gates/G0_PROJECT_DEFINITION.md`, `.project/INTAKE.md`, and `.project/research/PREPLANNING_REPORT.md`.",
                "Write `.project/gates/G0.md`.",
                "Include exactly one line: `Outcome: READY`, `Outcome: READY_WITH_ASSUMPTIONS`, `Outcome: RESEARCH_REQUIRED`, or `Outcome: NOT_YET_FEASIBLE`.",
                "If the outcome is `READY_WITH_ASSUMPTIONS`, explicitly record each assumption in `.project/assumptions.json` before advancing.",
                "Then run `python3 start.py advance`.",
            ],
        )
    if status == "CLASSIFICATION":
        return (
            "Classify the project",
            [
                "Select one primary profile, optional secondary profiles, and only the capabilities actually required.",
                "A human can run `python3 start.py classify` interactively.",
                "An AI can create a classification JSON file and run `python3 start.py classify --answers PATH`.",
            ],
        )
    if status == "DESIGN":
        actions = [
            "Complete `.project/PROJECT_CHARTER.md`.",
            "Complete `.project/ROOM_PLAN.md`; create rooms only for distinct expertise, context, authority, or independent verification.",
            "Complete `.project/TESTING_PLAN.md`; choose tests from actual failure surfaces, including unit tests only where they add value.",
        ]
        profiles = {state["project"].get("primary_profile"), *state["project"].get("secondary_profiles", [])}
        if "application" in profiles:
            actions.append("Complete `.project/security/S0_SECURITY_CONTEXT.md` before leaving DESIGN.")
        actions += [
            "Use the profile-specific questions under `bootstrap/questions/` only when they are materially relevant.",
            "Replace each required artifact's `Status: DRAFT` with `Status: COMPLETE`, then run `python3 start.py advance`.",
        ]
        return ("Complete initial project design", actions)
    if status == "PRE_PILOT":
        return (
            "Plan the pilot and run G1",
            [
                "Initial project setup is complete.",
                "Use `pilot/PRE_PILOT.md`, `pilot/PILOT_PLAN_TEMPLATE.md`, `testing/TEST_STRATEGY.md`, and `gates/G1_PILOT_READINESS.md`.",
                "For applications, also apply the security lifecycle in `security/SECURITY_LIFECYCLE.md`.",
            ],
        )
    if status == "STOPPED":
        return ("Project is stopped at G0", ["Reformulate the project before restarting intake or research."])
    return ("Continue according to the lifecycle", ["Read `lifecycle/LIFECYCLE.md` and the current project state."])


def write_next(state: dict[str, Any]) -> None:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    title, actions = next_instructions(state)
    lines = [
        "# Next Project Action",
        "",
        f"Project: {state['project']['name']}",
        f"Status: {state['project']['status']}",
        f"Next action: {state['next_action']}",
        "",
        f"## {title}",
        "",
    ]
    lines.extend(f"{i}. {action}" for i, action in enumerate(actions, 1))
    lines += [
        "",
        "## AI instruction",
        "",
        "Do not skip the current gate or invent missing evidence. Use existing project context before asking the user to repeat information.",
        "",
    ]
    NEXT_MD.write_text("\n".join(lines), encoding="utf-8")


def init_project(answer_file: str | None, project_name: str | None) -> int:
    if STATE_PATH.exists():
        state = load_state()
        print(f"Project is already initialized: {state['project']['name']} ({state['project']['status']}).")
        print(f"Run `python3 start.py status` or read {NEXT_MD.relative_to(ROOT)}.")
        return 0

    if answer_file:
        raw = load_json(Path(answer_file))
        raw = raw.get("answers", raw)
        answers = validate_answers(raw)
    else:
        if not sys.stdin.isatty():
            print_noninteractive_init_help()
            return 0
        answers = collect_interactive_answers()

    name = (project_name or "").strip()
    if not name and sys.stdin.isatty() and not answer_file:
        suggested = derive_name(answers["goal"])
        entered = input(f"\nProject name [{suggested}]\n> ").strip()
        name = entered or suggested
    if not name:
        name = derive_name(answers["goal"])

    RUNTIME.mkdir(parents=True, exist_ok=True)
    write_intake(answers, name)
    state = new_state(name)
    save_state(state)
    (RUNTIME / "research").mkdir(exist_ok=True)
    (RUNTIME / "gates").mkdir(exist_ok=True)
    (RUNTIME / "pilot").mkdir(exist_ok=True)
    create_preplanning_template(state)

    print(f"\nInitialized project: {name}")
    print("Current stage: PREPLANNING")
    print(f"Next instructions: {NEXT_MD.relative_to(ROOT)}")
    print("\nOpen this repository in GPT/Claude and instruct it to read `AI_START_HERE.md` and `.project/NEXT.md`.")
    return 0


def print_noninteractive_init_help() -> None:
    print("Project is not initialized and stdin is non-interactive.")
    print("Ask the user the questions in `bootstrap/questions/universal.json`, save answers as JSON, then run:")
    print("  python3 start.py init --answers PATH_TO_ANSWERS.json --name PROJECT_NAME")
    print("Required JSON keys: goal, problem, user, first_useful_result, success")


def print_status() -> int:
    state = load_state()
    if not state:
        print("project.status = UNINITIALIZED")
        print("next_action = DEFINE_PROJECT")
        print("Run: python3 start.py")
        return 0
    p = state["project"]
    print(f"project.name = {p['name']}")
    print(f"project.status = {p['status']}")
    print(f"project.version_status = {p['version_status']}")
    print(f"project.primary_profile = {p.get('primary_profile') or 'UNSET'}")
    print(f"next_action = {state['next_action']}")
    return 0


def print_next() -> int:
    state = load_state()
    if not state:
        print("Run `python3 start.py` to initialize the project.")
        return 0
    write_next(state)
    print(NEXT_MD.read_text(encoding="utf-8"))
    return 0


def contains_complete(path: Path) -> bool:
    if not path.exists():
        return False
    return bool(re.search(r"^Status:\s*COMPLETE\s*$", path.read_text(encoding="utf-8"), re.M | re.I))


def parse_g0(path: Path) -> str | None:
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    match = re.search(
        r"^Outcome:\s*(READY_WITH_ASSUMPTIONS|READY|RESEARCH_REQUIRED|NOT_YET_FEASIBLE)\s*$",
        text,
        re.M | re.I,
    )
    return match.group(1).upper() if match else None


def write_authored_seed(path: Path, content: str) -> bool:
    """Write an authored decision seed once; never overwrite an existing authored artifact."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def create_charter(state: dict[str, Any]) -> bool:
    intake = load_json(INTAKE_JSON)["answers"]
    p = state["project"]
    g0_record = state.get("gates", {}).get("G0", {})
    g0_outcome = g0_record.get("outcome") if isinstance(g0_record, dict) else None
    assumptions_ref = (
        "\n- Structured assumptions: .project/assumptions.json"
        if g0_outcome == "READY_WITH_ASSUMPTIONS"
        else ""
    )
    content = f"""# Project Charter — {p['name']}

Status: DRAFT

## Purpose

{intake.get('goal') or '_Complete from evidence._'}

## Problem

{intake.get('problem') or '_Complete from evidence._'}

## Primary User / Beneficiary

{intake.get('user') or '_Complete from evidence._'}

## Minimum Demonstrable Project

Candidate first useful result: {intake.get('first_useful_result') or '_To define._'}

Use the authored MDP source referenced below for the full decision record.

## Success Criteria

{intake.get('success') or '_To define._'}

## Hard Constraints

{intake.get('constraints') or '_None recorded yet._'}

## Existing Assets / Reuse

{intake.get('existing_assets') or '_None recorded yet._'}

## Critical Unknowns

{intake.get('unknowns') or '_None recorded yet._'}

## Framework State at Seed

- Lifecycle status: {p.get('status') or 'UNAVAILABLE'}
- Version status: {p.get('version_status') or 'UNAVAILABLE'}
- G0 outcome: {g0_outcome or 'UNAVAILABLE'}

## Classification

- Primary profile: {p.get('primary_profile') or 'UNAVAILABLE'}
- Secondary profiles: {', '.join(p.get('secondary_profiles', [])) or 'None'}
- Capabilities: {', '.join(p.get('capabilities', [])) or 'None'}

## Source References

- Intake: .project/INTAKE.md
- Minimum Demonstrable Project (MDP): .project/MDP.md
- G0 decision: .project/gates/G0.md
- Classification: .project/classification.json
- Canonical project state: .project/project.json{assumptions_ref}

## Workstreams / Rooms

_Define only distinct expertise, context, authority, or independent verification boundaries._

## Testing / Validation Surfaces

_Derive from actual failure surfaces; do not add test types by habit._

## Security Posture

_For application projects, apply S0 immediately and derive security depth from maturity, exposure, data sensitivity, privilege, and regulatory impact._

## Explicit Exclusions


## Major Risks


## Evidence Requirements


## Context Strategy

- L0 global invariants:
- L1 project snapshot:
- L2 task context:
- L3 retrieve on demand:
"""
    return write_authored_seed(RUNTIME / "PROJECT_CHARTER.md", content)


def create_design_artifacts(state: dict[str, Any]) -> None:
    create_charter(state)
    p = state["project"]
    write_authored_seed(
        RUNTIME / "ROOM_PLAN.md",
        f"""# Room / Workstream Plan — {p['name']}

Status: DRAFT

## Rule

A permanent room requires distinct expertise, independent context, separate authority, or independent verification. Folders do not automatically create rooms.

## Proposed Rooms

| ID | Room | Purpose | Why separate? | Completion criterion |
|---|---|---|---|---|
| 00 | Control | Project-level scope, priorities, integration, gates | Authority boundary | Project state is governed consistently |

_Add only justified specialist rooms. Profiles and capabilities do not automatically create rooms._

## Dashboard Function

Define how project state will be rendered without creating a second source of truth.
""",
    )
    write_authored_seed(
        RUNTIME / "TESTING_PLAN.md",
        f"""# Testing / Validation Plan — {p['name']}

Status: DRAFT

Use testing/test-matrix.yaml and ask: what can fail, and what is the cheapest deterministic or evidentiary test that detects it?

## Failure Surfaces

| Failure surface | Test / validation | Why needed | Gate / stage |
|---|---|---|---|

## Unit Testing

State which deterministic logic requires unit tests and which parts require other validation instead.

## Integration / End-to-End / Domain Validation


## Acceptance Evidence

""",
    )
    profiles = {p.get("primary_profile"), *p.get("secondary_profiles", [])}
    if "application" in profiles:
        secdir = RUNTIME / "security"
        secdir.mkdir(exist_ok=True)
        write_authored_seed(
            secdir / "S0_SECURITY_CONTEXT.md",
            f"""# S0 Security Context — {p['name']}

Status: DRAFT

Version status: {p.get('version_status', 'CONCEPT')}

Complete this using security/SECURITY_LIFECYCLE.md and security/security-policy.yaml.

## Exposure

- Local only / private network / limited external / public:

## Data Sensitivity

- Public / internal / personal / sensitive / high-impact:

## Authentication and Authorization

- Authentication required?
- Multiple privilege roles?
- Administrative or system-control actions?

## Interfaces

- Externally accessible API?
- File upload?
- Device control?

## Regulatory / Compliance Impact


## Effective Initial Security Level

- BASIC / STANDARD / ELEVATED / HIGH:

## Security Function Placement

- Dedicated Security Room required? YES / NO
- If NO, which room/function owns security?

## Initial Security Actions

""",
        )


def archive_research_cycle(state: dict[str, Any]) -> None:
    cycle = int(state.get("research_cycle", 1))
    report = RUNTIME / "research" / "PREPLANNING_REPORT.md"
    gate = RUNTIME / "gates" / "G0.md"
    if report.exists():
        report.rename(report.with_name(f"PREPLANNING_REPORT_cycle_{cycle}.md"))
    if gate.exists():
        gate.rename(gate.with_name(f"G0_cycle_{cycle}.md"))
    mdp = RUNTIME / "MDP.md"
    if mdp.exists():
        mdp.rename(RUNTIME / f"MDP_cycle_{cycle}.md")
    state["research_cycle"] = cycle + 1
    create_preplanning_template(state)


def advance() -> int:
    state = load_state()
    if not state:
        print("Project is not initialized. Run `python3 start.py` first.")
        return 2

    status = state["project"]["status"]

    if status == "PREPLANNING":
        report = RUNTIME / "research" / "PREPLANNING_REPORT.md"
        if not contains_complete(report):
            print(f"Cannot advance: {report.relative_to(ROOT)} is missing or lacks `Status: COMPLETE`.")
            return 2
        state["project"]["status"] = "MDP"
        state["next_action"] = "DEFINE_MDP"
        create_mdp_template(state)
        save_state(state, "PREPLANNING_COMPLETED")
    elif status == "MDP":
        mdp = RUNTIME / "MDP.md"
        if not contains_complete(mdp):
            print("Cannot advance: `.project/MDP.md` must contain `Status: COMPLETE`.")
            return 2
        state["project"]["status"] = "G0"
        state["next_action"] = "RUN_G0"
        save_state(state, "MDP_DEFINED")
    elif status == "G0":
        outcome = parse_g0(RUNTIME / "gates" / "G0.md")
        if not outcome:
            print("Cannot advance: `.project/gates/G0.md` is missing a valid `Outcome:` line.")
            return 2
        if outcome == "READY_WITH_ASSUMPTIONS":
            try:
                load_assumptions(ASSUMPTIONS_JSON, require_nonempty=True)
            except ValueError as exc:
                print("Cannot advance: G0 outcome READY_WITH_ASSUMPTIONS requires a valid non-empty `.project/assumptions.json`.")
                print("Required fields per assumption: id, statement, evidence_required, resolve_by_gate, status.")
                print("Allowed status values: OPEN, CONFIRMED, REFUTED, SUPERSEDED.")
                print(f"Next action: create or correct `.project/assumptions.json`, then run `python3 start.py advance` again. ({exc})")
                return 2
        state.setdefault("gates", {})["G0"] = {"outcome": outcome, "recorded_at": now_iso()}
        if outcome in {"READY", "READY_WITH_ASSUMPTIONS"}:
            state["project"]["status"] = "CLASSIFICATION"
            state["next_action"] = "CLASSIFY_PROJECT"
            event = f"G0_{outcome}"
        elif outcome == "RESEARCH_REQUIRED":
            archive_research_cycle(state)
            state["project"]["status"] = "PREPLANNING"
            state["next_action"] = "RUN_TARGETED_PREPLANNING_RESEARCH"
            event = "G0_RESEARCH_REQUIRED"
        else:
            state["project"]["status"] = "STOPPED"
            state["next_action"] = "REFORMULATE_OR_STOP"
            event = "G0_NOT_YET_FEASIBLE"
        save_state(state, event)
    elif status == "DESIGN":
        required = [
            RUNTIME / "PROJECT_CHARTER.md",
            RUNTIME / "ROOM_PLAN.md",
            RUNTIME / "TESTING_PLAN.md",
        ]
        profiles = {state["project"].get("primary_profile"), *state["project"].get("secondary_profiles", [])}
        if "application" in profiles:
            required.append(RUNTIME / "security" / "S0_SECURITY_CONTEXT.md")
        incomplete = [p for p in required if not contains_complete(p)]
        if incomplete:
            print("Cannot advance: the following DESIGN artifacts must contain `Status: COMPLETE`:")
            for p in incomplete:
                print(" -", p.relative_to(ROOT))
            return 2
        state["project"]["status"] = "PRE_PILOT"
        state["project"]["version_status"] = "PRE_PILOT"
        state["next_action"] = "PLAN_PILOT_AND_RUN_G1"
        save_state(state, "INITIAL_PROJECT_SETUP_COMPLETED")
    elif status == "CLASSIFICATION":
        print("Run `python3 start.py classify` before advancing.")
        return 2
    else:
        print(f"Automatic setup advancement is not defined for status {status}.")
        print("Follow `.project/NEXT.md` and `lifecycle/LIFECYCLE.md`.")
        return 2

    print_status()
    print(f"Next instructions: {NEXT_MD.relative_to(ROOT)}")
    return 0


def parse_list_input(prompt: str, allowed: list[str], allow_empty: bool = True) -> list[str]:
    print("\nAvailable: " + ", ".join(allowed))
    while True:
        raw = input(prompt).strip()
        if not raw and allow_empty:
            return []
        vals = [v.strip() for v in raw.split(",") if v.strip()]
        invalid = [v for v in vals if v not in allowed]
        if not invalid:
            return vals
        print("Unknown value(s): " + ", ".join(invalid))


def validate_classification(raw: dict[str, Any]) -> dict[str, Any]:
    primary = raw.get("primary_profile")
    secondary = raw.get("secondary_profiles", [])
    capabilities = raw.get("capabilities", [])
    if primary not in PROFILE_IDS:
        raise ValueError(f"primary_profile must be one of: {', '.join(PROFILE_IDS)}")
    if not isinstance(secondary, list) or any(x not in PROFILE_IDS for x in secondary):
        raise ValueError("secondary_profiles contains an unknown profile")
    if primary in secondary:
        secondary = [x for x in secondary if x != primary]
    if not isinstance(capabilities, list) or any(x not in CAPABILITY_IDS for x in capabilities):
        raise ValueError("capabilities contains an unknown capability")
    return {
        "primary_profile": primary,
        "secondary_profiles": list(dict.fromkeys(secondary)),
        "capabilities": list(dict.fromkeys(capabilities)),
    }


def classify(answer_file: str | None) -> int:
    state = load_state()
    if not state or state["project"]["status"] != "CLASSIFICATION":
        print("Classification is only available after G0 passes.")
        return 2

    if answer_file:
        selection = validate_classification(load_json(Path(answer_file)))
    else:
        if not sys.stdin.isatty():
            print("Non-interactive mode: create JSON with primary_profile, secondary_profiles, capabilities, then run:")
            print("  python3 start.py classify --answers PATH")
            return 2
        print("\nPROJECT CLASSIFICATION\n")
        print("Primary profiles: " + ", ".join(PROFILE_IDS))
        while True:
            primary = input("Primary profile: ").strip()
            if primary in PROFILE_IDS:
                break
            print("Choose one listed profile.")
        secondary = parse_list_input("Secondary profiles (comma-separated, blank for none): ", PROFILE_IDS)
        capabilities = parse_list_input("Capabilities (comma-separated, blank for none): ", CAPABILITY_IDS)
        selection = validate_classification(
            {"primary_profile": primary, "secondary_profiles": secondary, "capabilities": capabilities}
        )

    p = state["project"]
    p.update(selection)
    save_json(RUNTIME / "classification.json", selection)
    p["status"] = "DESIGN"
    state["next_action"] = "COMPLETE_PROJECT_CHARTER"
    create_design_artifacts(state)
    save_state(state, "PROJECT_CLASSIFIED")

    print("Project classification saved.")
    print("Initial DESIGN artifacts created under `.project/`.")
    print(f"Next instructions: {NEXT_MD.relative_to(ROOT)}")
    return 0


def resume() -> int:
    state = load_state()
    if not state:
        return init_project(None, None)
    print_status()
    write_next(state)
    print(f"Next instructions: {NEXT_MD.relative_to(ROOT)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Initialize or resume a project created from project-operating-template.")
    sub = p.add_subparsers(dest="command")

    init = sub.add_parser("init", help="initialize a new project")
    init.add_argument("--answers", help="JSON file containing intake answers")
    init.add_argument("--name", help="project name; derived from the goal when omitted")

    sub.add_parser("status", help="show project state")
    sub.add_parser("next", help="print current next-step instructions")
    sub.add_parser("advance", help="advance when the current required artifact is complete")

    classify_p = sub.add_parser("classify", help="select project profile(s) and capabilities after G0")
    classify_p.add_argument("--answers", help="JSON file with classification fields")
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        assert_project_root_isolated(ROOT)
    except RuntimeError as exc:
        print(f"SAFETY STOP: {exc}", file=sys.stderr)
        print(
            "Create or move this project to a neutral workspace outside every other project repository/worktree before initialization.",
            file=sys.stderr,
        )
        return 3

    args = build_parser().parse_args(argv)
    try:
        if args.command is None:
            return resume()
        if args.command == "init":
            return init_project(args.answers, args.name)
        if args.command == "status":
            return print_status()
        if args.command == "next":
            return print_next()
        if args.command == "advance":
            return advance()
        if args.command == "classify":
            return classify(args.answers)
        return 2
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
