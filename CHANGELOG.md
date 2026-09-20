# Changelog

## 0.3.3-alpha.1 — 2026-09-20

- Added shared Git-native execution-boundary inspection with text/JSON output and explicit handling of unrelated execution paths.
- Added safe existing-project migration for directory and ZIP sources using separate PLAN/APPLY operations, isolated imports, drift checks, byte/SHA256 verification, and provenance.
- Added structured G0 assumptions required only for `READY_WITH_ASSUMPTIONS`; `READY` projects remain unaffected.
- Added compact read-only project summary output without introducing a persistent summary state file.
- Reduced repeated design typing through write-once artifact seeding from known intake/classification/G0 state and references to authored MDP/G0 sources.
- Added direct migration CLI integration coverage and expanded CI to run repository validation, unit tests, setup/migration smoke tests, and Python compilation.
- No lifecycle stage, mandatory room, runtime dependency, synchronization engine, or consumer-project auto-update was added.


## 0.3.2-alpha.1 — 2026-09-20

- Added neutral-workspace preflight for template-derived project creation.
- Added `scripts/create_project.py` to create the remote separately from cloning and use an explicit destination.
- Added startup-time refusal when a template-derived project is nested inside another Git repository/worktree.
- Added repository-identity/private-visibility/fresh-state verification before migration begins.
- Added tests covering ordinary repositories and Git worktree `.git` files.
- Replaced unsafe user-facing `gh repo create --clone` guidance with the isolated creation workflow.
- Standardized user-facing shell examples on `python3`.
- Clarified that the triggering incident was cross-project execution-boundary contamination during adoption, not source-project ownership transfer.

## 0.3.1-alpha.1 — 2026-09-20

- Separated task authority from execution agent/environment.
- Added optional environment-bound task/result fields for repository, worktree, branch, and base/result SHA evidence.
- Added \`EXECUTION_DELEGATION\` protocol.
- Added formal Control-to-Control communication protocol with independent project acceptance boundaries.
- Added repository-boundary policy and validation against unapproved nested Git repositories.
- Added migration guidance for existing projects; no automatic source-project mutation.
- Clarified that environment access failure is an execution blocker rather than an ownership transfer.

## 0.3.0-alpha.1 — 2026-09-19

- Added \`python start.py\` as the zero-dependency project initialization/resume entry point.
- Added interactive and AI/non-interactive intake modes.
- Added runtime \`.project/\` state separate from reusable framework definitions.
- Added deterministic handoff generation via \`.project/NEXT.md\`.
- Added pre-planning → G0 → classification → charter → pre-pilot setup transitions.
- Added GPT/Codex (\`AGENTS.md\`) and Claude (\`CLAUDE.md\`) startup instructions.
- Moved lifecycle, gates, governance, and schemas into the simplified repository structure.
- Added machine-readable universal and profile-specific intake question sets.
- Expanded structural validation to verify the startup entry point.

## 0.2.0-alpha.1 — 2026-09-19

Initial executable repository skeleton.

Adds:
- universal project lifecycle from intake through release;
- pre-planning research and pilot gates;
- profile-based project classification;
- capability-driven scaffolding;
- risk-specific testing;
- application security lifecycle and Security Room rules;
- Control, specialist, dashboard, and inter-room protocols;
- canonical project state and evidence concepts;
- Team Sync and Complexity Gate;
- dashboard token/context efficiency;
- deterministic repository validation and scheduled health checks.

This is an alpha framework. Thresholds and profile defaults are provisional until validated across real projects.
