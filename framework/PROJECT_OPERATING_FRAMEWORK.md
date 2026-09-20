# Project Operating Framework — Canonical Specification

**Framework version:** 0.3.3-alpha.1
**Status:** Alpha / reusable template under empirical validation

## Design target

This repository is a reusable project bootstrap and operating model. It converts an idea into a governed, evidence-backed project without requiring the user to invent project-management structure from scratch.

The framework is state-centric:
- projects, workstreams, tasks, artifacts, decisions, evidence, dependencies, and gates are durable;
- chat sessions are disposable execution contexts;
- Control owns project-level scope, priorities, integration, and completion authority;
- specialist rooms own bounded work;
- execution environments may be separate from the rooms that own work;
- the Dashboard renders canonical state and does not invent it.

## Core composition

\`\`\`text
Universal lifecycle
+ project profile
+ capability modules
+ risk-specific validation/security
\`\`\`

## Lifecycle

1. Intake
2. Pre-planning research
3. MDP definition
4. G0 Project Definition
5. Project classification
6. Project charter / design
7. Pre-pilot planning
8. G1 Pilot Readiness
9. Pilot implementation
10. Pilot validation
11. G2 Pilot Validation
12. Expansion / full development
13. recurring Team Sync and Complexity Gates
14. G3 release/milestone
15. production/maintenance when applicable

## MDP

The Minimum Demonstrable Project is the smallest implementation that can test whether the central idea is meaningful:

\`\`\`text
one meaningful input
→ one central mechanism
→ one useful output
→ one validation method
\`\`\`

## Project profiles

- Application
- Knowledge / Publication
- Research / Data / Dashboard
- Device / IoT
- Automation / Integration / Service

Profiles are composable. Profile selection informs the starting backbone; it does not freeze architecture.

## Rooms

Permanent rooms require a concrete reason: expertise, context isolation, authority separation, or independent verification. Folder boundaries do not automatically create rooms.

Room ownership is separate from execution capability. A canonical room may delegate implementation to an authorized execution agent/environment while retaining task ownership. See \`framework/EXECUTION_AUTHORITY_MODEL.md\`.

## Execution delegation

For environment-bound or delegated work, tasks may identify:

- authority owner;
- executor;
- authorized environment;
- repository/worktree/branch/base SHA;
- evidence return destination;
- verification owner.

These fields are optional when owner, executor, environment, and verifier are effectively the same.

Execution evidence must return to the owning authority before project state is promoted unless a different verification authority is explicitly assigned.

## Cross-project communication

Independently governed projects communicate Control-to-Control.

Communication does not equal synchronization.

A Control-to-Control message:
- identifies source and target projects/Controls;
- preserves each project's authority boundary;
- states whether cross-project mutation is authorized;
- carries evidence/references rather than silently copying project state;
- requires independent target acceptance before any proposal becomes canonical.

Use \`protocols/CONTROL_TO_CONTROL.yaml\`.

## Project creation boundary

Template-derived projects must be created as independent repositories in a verified neutral workspace.

Project creation must not inherit an arbitrary current working directory. The preferred creation flow performs a neutral-workspace preflight, creates the remote first, clones to an explicit destination, verifies repository identity, and only then permits initialization or source migration.

Startup also refuses a project whose parent chain contains another Git repository/worktree unless an intentional nesting exception has been explicitly governed.

See `docs/PROJECT_CREATION_SAFETY.md`.

## Repository boundaries

A template or another project repository must not be nested inside an implementation worktree merely for communication, migration, or reuse.

Cross-project reuse should use:
- template-derived repository creation;
- releases;
- patches;
- migration proposals;
- explicit artifact transfer;
- intentionally authorized submodules/vendor directories when documented.

Unexpected nested Git metadata is a repository-boundary violation unless listed in \`repository-boundaries.json\`.

## Application security

Security is mandatory as a function for the Application profile. Dedicated room generation is risk-driven. Security depth scales with maturity, exposure, data, privilege, and regulatory impact.

## Testing

Validation is selected by the project's failure surface. Unit testing is default for deterministic code logic but not imposed on non-code work where another verification mechanism is stronger.

## Team Sync

Rooms submit compact deltas. Control produces a canonical snapshot. Team Sync exists to reveal blockers, hidden dependencies, duplicated work, simplification opportunities, and structural problems.

## Complexity Gate

The project periodically asks whether it can remove:
- rooms;
- layers;
- code paths;
- dependencies;
- handoffs;
- documents;
- repeated context;
- custom implementations replaceable by existing tools.

Simplification changes should be measured where possible.

## Token/context efficiency

Context follows four levels:
- L0 global invariants;
- L1 compact project snapshot;
- L2 task-specific context;
- L3 historical material retrieved only on demand.

Token metrics are operational observability. Exact and estimated values must never be silently mixed.

## Repository maintenance

Automate deterministic checks and safe fixes. Destructive cleanup, major refactors, dependency removals, architectural changes, and cross-project mutations require review.

## Authority

Default precedence:
1. accepted code/tests/verified outputs;
2. structured canonical state;
3. accepted decisions;
4. canonical documentation;
5. active tasks/evidence;
6. room reports;
7. chat history.

## Principle

The framework exists to reduce cognitive and contextual entropy. Any mechanism that creates more recurring cost than value is a candidate for removal.

## 0.3.3-alpha.1 operational hardening

This release preserves the validated lifecycle and adds bounded operational hardening:

- one shared Git-native execution-boundary inspection exposed through `python3 start.py environment`;
- PLAN/APPLY migration for existing directory and ZIP sources after a clean destination project is created;
- structured assumptions required only when G0 records `READY_WITH_ASSUMPTIONS`;
- `python3 start.py summary` as a read-only generated view of structured project state;
- write-once pre-population of authored design artifacts from already-known structured state.

Migration imports source material into the isolated default namespace `archive/pre_template_source/`. It does not automatically activate, normalize, overlay, restructure, or merge imported material.

Generated views are not canonical persisted state, and authored decision artifacts are not live-synchronized after creation.

See `docs/RELEASE_0.3.3-alpha.1.md` for the release and migration note.
