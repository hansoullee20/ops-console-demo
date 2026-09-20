# Using This Repository as a GitHub Template

## Canonical framework repository

Keep `project-operating-template` as the maintained framework source and GitHub Template repository.

## Mandatory creation boundary

A new project must be created in a neutral local workspace outside:

- every existing project repository;
- every Git worktree;
- the canonical Project Operating Template checkout;
- any other template-derived project.

Do not create a new project with `gh repo create --clone` from an arbitrary current directory. The clone target is otherwise derived from that directory and can accidentally become a nested repository inside another project.

## Preferred creation command

From the canonical template checkout, run:

```bash
python3 scripts/create_project.py \
  --repo OWNER/NEW_PROJECT \
  --workspace "$HOME/projects"
```

The creator:

1. resolves the workspace path;
2. refuses a workspace inside any Git repository/worktree;
3. creates the private GitHub repository from the template without cloning;
4. clones to an explicit destination;
5. verifies the destination is not nested inside another Git repository/worktree;
6. verifies GitHub repository identity and private visibility;
7. verifies the fresh runtime state is exactly:

```text
project.status = UNINITIALIZED
next_action = DEFINE_PROJECT
```

Only after those checks pass should source-project files be migrated.

## Manual fallback

If the helper cannot be used, perform the same boundary check explicitly:

```bash
mkdir -p "$HOME/projects"
cd "$HOME/projects"

pwd -P
git rev-parse --show-toplevel 2>/dev/null || echo "NOT_INSIDE_GIT_REPOSITORY"
```

The required result is:

```text
NOT_INSIDE_GIT_REPOSITORY
```

Then create and clone separately:

```bash
gh repo create OWNER/NEW_PROJECT \
  --template OWNER/project-operating-template \
  --private

gh repo clone OWNER/NEW_PROJECT "$HOME/projects/NEW_PROJECT"

cd "$HOME/projects/NEW_PROJECT"
pwd -P
git rev-parse --show-toplevel
git remote -v
python3 start.py status
```

Do not migrate source material until repository identity and the fresh `UNINITIALIZED` state are verified.

## Runtime state

The root `project.yaml` belongs to the reusable template bootstrap.

After initialization, the new project's canonical runtime state is:

```text
.project/project.json
```

Commit `.project/` in the instantiated project so state, gates, decisions, and handoffs survive AI-session replacement.

## Framework lineage

`.project/project.json` records the framework version used at initialization. Future template updates should not silently rewrite existing projects.

## Existing-project migration

New-project creation and existing-project migration are separate operations. After the new independent destination repository is created and verified, plan the import from inside that destination:

```bash
python3 scripts/migrate_project.py plan --source /ABSOLUTE/PATH/TO/SOURCE
```

Review the generated JSON plan under `.project/migrations/plans/`.

For a Git source, tracked files are the default import inventory and untracked files are reported separately rather than silently copied. For a non-Git directory, the filesystem is inventoried deterministically. Git metadata and common generated state such as `__pycache__/`, virtual environments, caches, and `node_modules/` are excluded and recorded.

ZIP archives are inspected before staging. Absolute paths, `..` traversal, ambiguous/unsafe paths, and unsafe special or symlink-like entries block the plan.

If suspicious secret-risk filenames would be included, the plan is blocked. Remove or exclude that material and regenerate the plan.

Apply only a reviewed plan with `PLAN_STATUS=READY_TO_APPLY`:

```bash
python3 scripts/migrate_project.py apply --plan .project/migrations/plans/PLAN_ID.json
```

APPLY rechecks source/destination identity, stages outside the final namespace, imports only planned files, verifies byte sizes and SHA256 values, and writes provenance under `.project/migrations/records/`.

The default import namespace is `archive/pre_template_source/`. Imported material is evidence/source material; it is not automatically overlaid, activated, normalized, or merged into the template root.

This release supports directory and ZIP sources only. It does not provide TAR import, remote cloning, cloud import, smart merging, automatic architecture inference, or ongoing template synchronization.

See `docs/RELEASE_0.3.3-alpha.1.md`.
