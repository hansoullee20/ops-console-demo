# Getting Started

## Before initialization: verify repository isolation

If this project was just created from the template, first run:

```bash
python3 start.py status
```

The command now refuses to operate when the project root is nested inside another Git repository/worktree.

If you have not created the project repository yet, use `docs/USING_AS_TEMPLATE.md` and the safe creator rather than cloning into the current directory.

## The only command to remember first

```bash
python3 start.py
```

A fresh copy starts at `UNINITIALIZED`.

### Human-driven initialization

Running `python3 start.py` in an interactive terminal asks the universal intake questions, records the answers, and transitions the project to `PREPLANNING`.

### GPT / Claude / coding-agent initialization

1. Run `python3 start.py status`.
2. If `UNINITIALIZED`, read `AI_START_HERE.md`.
3. Ask the user only the questions from `bootstrap/questions/universal.json` that are not already answered by available context.
4. Save the answers as JSON.
5. Run:

```bash
python3 start.py init --answers PATH --name PROJECT_NAME
```

6. Read `.project/NEXT.md` and follow the next lifecycle step.

## Setup controller

```bash
python3 start.py status
python3 start.py next
python3 start.py advance
python3 start.py classify
```

The setup controller currently automates the startup state transitions through:

```text
UNINITIALIZED
→ PREPLANNING
→ MDP
→ G0
→ CLASSIFICATION
→ DESIGN
→ PRE_PILOT
```

Research and gate judgment are intentionally not automated. The controller advances only when the corresponding artifact exists and carries the required completion/outcome marker.

At `PRE_PILOT`, initial project setup is complete and the project proceeds through the normal pilot lifecycle.

## What DESIGN must finish before PRE_PILOT

After G0 and project classification, the controller generates:

```text
.project/PROJECT_CHARTER.md
.project/ROOM_PLAN.md
.project/TESTING_PLAN.md
```

Application projects also receive:

```text
.project/security/S0_SECURITY_CONTEXT.md
```

All required DESIGN artifacts must contain `Status: COMPLETE` before `python3 start.py advance` will transition the project to `PRE_PILOT`.

## Inspect current project state compactly

```bash
python3 start.py environment
python3 start.py environment --json
python3 start.py summary
python3 start.py summary --json
```

`environment` reports local execution-boundary evidence. A current working directory outside the inspected project is not reported as plain `SAFE`. `summary` reads structured state and does not create `SUMMARY.md`.

## G0 assumptions

If G0 outcome is `READY_WITH_ASSUMPTIONS`, create `.project/assumptions.json` before running `python3 start.py advance`.

Each assumption requires `id`, `statement`, `evidence_required`, `resolve_by_gate`, and `status`. Allowed statuses are `OPEN`, `CONFIRMED`, `REFUTED`, and `SUPERSEDED`. Optional fields are `owner`, `evidence_refs`, and `resolution`.

A G0 outcome of `READY` does not require an assumptions file.

## Existing-project migration

Migration is performed only after a clean destination project exists. Use the PLAN/APPLY flow documented in `docs/RELEASE_0.3.3-alpha.1.md` and `docs/USING_AS_TEMPLATE.md`. Imported material remains isolated source/evidence until Control explicitly decides what becomes active.
