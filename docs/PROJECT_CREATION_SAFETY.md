# Project Creation Safety

## Rule

A template-derived project is an independent repository by default.

The project must not be created, cloned, or initialized inside another project's repository or worktree merely because that happens to be the current shell directory.

## Failure being prevented

An AI or human may be operating in Project A and then start Project B. A command such as:

```bash
gh repo create OWNER/PROJECT_B --template OWNER/project-operating-template --private --clone
```

clones relative to the current working directory. If that directory belongs to Project A, Project B can become an unintended nested repository inside Project A.

This creates cross-project filesystem contamination even though GitHub repository authority remains separate.

## Required preflight

Before creating a project:

1. resolve the intended workspace with `pwd -P`;
2. verify that workspace is not inside any Git repository/worktree;
3. create the remote repository without cloning;
4. clone to an explicit absolute destination;
5. verify the new clone's Git top-level equals that destination;
6. verify remote repository identity and visibility;
7. verify `python3 start.py status` reports `UNINITIALIZED`;
8. only then migrate source material.

## Automated path

Use:

```bash
python3 scripts/create_project.py --repo OWNER/PROJECT --workspace /ABSOLUTE/NEUTRAL/WORKSPACE
```

## Startup defense

`start.py` also checks its parent directory chain. If another Git repository/worktree contains the project, startup stops before initialization.

This is a second line of defense. It does not make unsafe cloning acceptable; project creation should still use the preflighted creation path.

## Exceptions

Intentional submodules or nested repositories require explicit project governance authorization. They are not the default project-creation model and must not be introduced as an ad-hoc method of cross-project communication or migration.

## Runtime boundary inspection

For an existing template-derived project:

```bash
python3 start.py environment
python3 start.py environment --json
```

The default command is local-only. It reports project root, current path, Git top-level and Git directory/common directory evidence, superproject data where Git exposes it, branch/HEAD/origin, worktree dirtiness, local tool availability, filesystem writability, and the resulting execution-boundary classification.

A repository that is structurally safe does not receive plain `SAFE` when execution is occurring from a path outside that project. A child directory inside the same project remains valid.

`--network` adds an optional GitHub CLI execution/authentication check. Network availability does not change project authority.

Project creation establishes the independent repository. Existing-project migration happens afterward through the separate PLAN/APPLY workflow; migration does not make nested-repository creation acceptable.
