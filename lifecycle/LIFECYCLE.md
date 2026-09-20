# Universal Project Lifecycle

## Setup states

The executable startup controller uses:

```text
UNINITIALIZED
→ INTAKE (transient interactive/chat step)
→ PREPLANNING
→ MDP
→ G0
→ CLASSIFICATION
→ DESIGN
→ PRE_PILOT
```

`INTAKE` is normally transient: once the required intake answers are accepted, `.project/project.json` is created at `PREPLANNING`.

## Delivery lifecycle

From `PRE_PILOT` onward:

```text
PRE_PILOT
→ G1
→ PILOT
→ VALIDATION
→ G2
→ EXPANSION
→ G3
→ PRODUCTION
→ MAINTENANCE
```

G2 may also return the project to `REVISE_PILOT` or `RETURN_TO_RESEARCH`, or end the current formulation with `STOP`.

## Rules

- Architecture is provisional until G0.
- A formal MDP must exist before G0.
- Permanent room design follows project classification.
- DESIGN must complete the Project Charter, Room Plan, and Testing Plan; application projects must also complete S0 Security Context.
- G1 freezes the pilot only enough to build and validate it.
- G2 evaluates whether the pilot justifies expansion, not merely whether it runs.
- Team Sync and Complexity Gates recur during active work.
- Release/security gates scale with risk and project type.
