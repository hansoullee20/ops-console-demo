# G0 — Project Definition Gate

Evaluate:
- goal, problem, user, first useful outcome;
- success criteria;
- major constraints;
- existing assets;
- prior art;
- feasibility;
- critical unknowns and risks;
- simpler alternatives;
- MDP definition and testability.

Outcomes:
- `READY`
- `READY_WITH_ASSUMPTIONS`
- `RESEARCH_REQUIRED`
- `NOT_YET_FEASIBLE`

Before passing, explicitly ask whether the goal can be achieved with a smaller project or existing system.

## Structured assumptions for READY_WITH_ASSUMPTIONS

If the recorded outcome is `READY_WITH_ASSUMPTIONS`, the transition to classification requires a non-empty `.project/assumptions.json` artifact. Control/agent must state assumptions explicitly; the framework does not fabricate them from G0 prose.

Each assumption requires:

- `id`
- `statement`
- `evidence_required`
- `resolve_by_gate`
- `status`

Allowed statuses are `OPEN`, `CONFIRMED`, `REFUTED`, and `SUPERSEDED`. Optional fields are `owner`, `evidence_refs`, and `resolution`.

A `READY` outcome does not require an assumptions artifact.
