# Repository Structure

## Design rule

The repository separates reusable framework definitions from runtime state generated for a specific project.

```text
Reusable definitions                 Instantiated-project state
--------------------                 --------------------------
framework/                            .project/
lifecycle/
bootstrap/
gates/
pilot/
profiles/
capabilities/
rooms/
protocols/
security/
testing/
schemas/
dashboard/
generator/
scripts/
```

## Initial directory set

| Path | Purpose |
|---|---|
| `framework/` | Normative framework, principles, authority/context rules |
| `lifecycle/` | Universal lifecycle and state-transition documentation |
| `bootstrap/` | Intake, pre-planning, classification, charter, question sets |
| `gates/` | G0–G3 project gates plus gate guidance |
| `pilot/` | MDP, pre-pilot, pilot plan and validation templates |
| `profiles/` | Composable project-type backbones |
| `capabilities/` | Optional feature modules activated by need |
| `rooms/` | Control, specialist and dashboard room contracts |
| `protocols/` | Task, result, escalation, sync, decisions, evidence, complexity review |
| `security/` | Security lifecycle, room rules and policy |
| `testing/` | Risk/failure-surface driven validation strategy |
| `schemas/` | Reusable state-record schemas |
| `dashboard/` | Dashboard and token/context specifications |
| `generator/` | Future project-scaffold composition engine |
| `scripts/` | Setup, validation, status, health and maintenance tooling |
| `.project/` | Runtime state/artifacts for the project created from the template |

## Migration from v0.2 layout

| Previous path | Current path |
|---|---|
| `core/lifecycle/LIFECYCLE.md` | `lifecycle/LIFECYCLE.md` |
| `core/gates/*` | `gates/*` |
| `core/governance/*` | `framework/*` |
| `state/schemas/*` | `schemas/*` |
| root `project.yaml` | remains template/bootstrap metadata; instantiated runtime state is `.project/project.json` |

## Runtime-state rule

The template repository ships with no `.project/project.json`.

Running `python start.py` creates runtime state. In an instantiated project, `.project/project.json` becomes canonical machine-readable project state and should normally be committed.

This prevents reusable framework definitions from being mixed with one project's evolving task, gate, evidence and lifecycle state.

## Setup-flow acceptance test

The repository includes an end-to-end deterministic smoke test:

```bash
python scripts/smoke_test_setup.py
```

It runs a disposable copy of the repository through:

```text
UNINITIALIZED
→ PREPLANNING
→ MDP
→ G0
→ CLASSIFICATION
→ DESIGN
→ PRE_PILOT
```

This verifies the project-setup controller without polluting the template checkout with runtime state.
