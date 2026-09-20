# Project Intake

If the project is `UNINITIALIZED`, start with the repository entry point:

```bash
python start.py
```

For AI/non-interactive sessions, read `AI_START_HERE.md` and `bootstrap/questions/universal.json`, ask only unresolved questions, then initialize with `python start.py init --answers ...`.

Use existing context before asking questions. Ask only unresolved questions that materially change scope, feasibility, architecture, or validation.

## Tier 1

1. What are we trying to create?
2. What problem does it solve?
3. Who is it for?
4. What is the smallest first version that would already demonstrate useful value?
5. What constraints already exist?
6. What code/data/docs/prototypes/services already exist?
7. How will we know the first meaningful version works?
8. What are the biggest unknowns?

Classify statements as `HARD_CONSTRAINT`, `PREFERENCE`, `ASSUMPTION`, or `UNKNOWN` where that distinction matters.

## Output

Successful initialization creates:

```text
.project/project.json   canonical runtime project state
.project/intake.json    machine-readable intake
.project/INTAKE.md      human-readable intake
.project/NEXT.md        exact next-step handoff
```

The project then moves to `PREPLANNING`.
