# Project Runtime State

This directory belongs to the project instantiated from the template.

The template itself intentionally ships without `.project/project.json`. The first successful project initialization creates it and makes it the canonical machine-readable runtime state for that project.

Typical generated contents:

- `project.json` — canonical runtime state
- `intake.json` / `INTAKE.md` — project-definition answers
- `NEXT.md` — exact next-step handoff for a human or AI assistant
- `research/` — pre-planning research artifacts
- `gates/` — completed gate records
- `PROJECT_CHARTER.md` — project charter
- `classification.json` — selected profile/capabilities
- `pilot/` — pilot planning and validation artifacts

These files should normally be committed in projects created from this template so project state survives individual AI sessions.
