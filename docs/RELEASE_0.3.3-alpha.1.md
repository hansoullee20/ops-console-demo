# 0.3.3-alpha.1 Release and Migration Note

## Scope

0.3.3-alpha.1 is an operational-hardening release based on the first AERIS framework review. It does not redesign the validated lifecycle:

```text
UNINITIALIZED
→ PREPLANNING
→ MDP
→ G0
→ CLASSIFICATION
→ DESIGN
→ PRE_PILOT
```

No new mandatory gate, room, project profile, capability, runtime dependency, database, remote execution layer, or template synchronization engine is introduced.

## New operational controls

### Execution boundary

```bash
python3 start.py environment
python3 start.py environment --json
```

The default command is local-only. It reports Git/repository evidence and a deterministic execution-boundary classification. A project root is not reported as `SAFE` when the current execution path is outside that project. Use `--network` only when an optional GitHub CLI execution/authentication check is needed; network availability does not change project authority.

### Compact project state

```bash
python3 start.py summary
python3 start.py summary --json
```

Summary is a read-only generated view over structured state. It does not create or maintain `SUMMARY.md`.

### G0 assumptions

When G0 outcome is `READY_WITH_ASSUMPTIONS`, `.project/assumptions.json` must contain at least one explicit assumption with:

- `id`
- `statement`
- `evidence_required`
- `resolve_by_gate`
- `status`

Allowed statuses are `OPEN`, `CONFIRMED`, `REFUTED`, and `SUPERSEDED`. Optional fields are `owner`, `evidence_refs`, and `resolution`.

A G0 outcome of `READY` does not require an assumptions file.

## Existing-project migration

New project creation and existing-project migration remain separate operations.

First create a clean independent destination project. Then, from that destination repository, plan the import:

```bash
python3 scripts/migrate_project.py plan --source /ABSOLUTE/PATH/TO/SOURCE
```

Review the generated JSON plan. A Git source inventories tracked files and lists untracked files separately; untracked files are not copied by default. Common generated state and Git metadata are excluded and recorded. ZIP archives are inspected for traversal, absolute paths, and unsafe special/symlink-like entries before staging.

If a plan includes suspicious secret-risk material, it is blocked. Remove/exclude that source material and regenerate the plan; this release has no bypass that copies a blocked secret-like file.

Apply only a reviewed `READY_TO_APPLY` plan:

```bash
python3 scripts/migrate_project.py apply --plan .project/migrations/plans/PLAN_ID.json
```

APPLY rechecks source/destination identity, stages outside the final namespace, copies only plan-approved files, verifies byte size and SHA256, and writes one provenance record under `.project/migrations/records/`.

The default import namespace is:

```text
archive/pre_template_source/
```

Imported material is preserved as source/evidence. It is not automatically activated or merged into the template root.

Supported source types in this release are directories and ZIP archives only.

## Existing consumer projects

This release does not automatically modify consumer repositories. There is no Copier/Cruft-style persistent linkage or upgrade engine. Existing projects adopt these changes only through an explicit, reviewed project decision.

## Validation

The release validation stack is:

```bash
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -p "test_*.py"
python3 scripts/smoke_test_setup.py
python3 scripts/smoke_test_migration.py
python3 -m compileall scripts tests
```

CI runs the same required stack, with `scripts/project_status.py` retained as an additional regression check.
