# AI Start Here

## Repository boundary check

A template-derived project must be an independent repository. Never create or clone it inside another project's repository or worktree.

If you are creating the project rather than already inside a verified fresh clone, use the canonical safe creator from the template repository:

```bash
python3 scripts/create_project.py --repo OWNER/PROJECT --workspace /ABSOLUTE/NEUTRAL/WORKSPACE
```

Do not use `gh repo create --clone` from an arbitrary current working directory.

When this file is read inside a fresh project clone, `python3 start.py status` performs a parent-repository safety check and refuses initialization if the project is nested inside another Git repository/worktree.

This repository is designed to be copied into a new project and continued by an AI coding/research assistant such as GPT/Codex or Claude Code.

## First action

Run:

```bash
python3 start.py status
```

If the project is `UNINITIALIZED`, do not begin implementation.

### Interactive human session

Run:

```bash
python3 start.py
```

The initializer will ask the universal intake questions and move the project to `PREPLANNING`.

### AI/chat-driven session

If the terminal is non-interactive:

1. Read `bootstrap/questions/universal.json`.
2. Ask the user only unanswered required/relevant questions in chat.
3. Save the answers to a JSON file using the question IDs as keys.
4. Run:

```bash
python3 start.py init --answers PATH_TO_JSON --name PROJECT_NAME
```

Then read:

```text
.project/NEXT.md
```

Follow that file exactly. Do not skip gates or claim evidence that is not present.

## Resume behavior

On later sessions, always run:

```bash
python3 start.py status
python3 start.py next
```

The canonical runtime state is `.project/project.json` after initialization.

## Important

- Reuse context already available in the repository and conversation.
- Do not ask the user to repeat known information.
- Do not create every optional room/profile/capability.
- Architecture remains provisional until G0 passes.
- The initializer automates state transitions, not research judgment.

## Operational inspection

Use `python3 start.py environment` when repository/execution-boundary evidence is needed. Use `python3 start.py summary` for a compact read-only view of structured project state.

For an existing project, do not mix creation and import. First establish a clean independent destination with the normal creation path, then follow `docs/RELEASE_0.3.3-alpha.1.md` and `docs/USING_AS_TEMPLATE.md` for migration PLAN/APPLY.

If G0 records `READY_WITH_ASSUMPTIONS`, explicitly create and validate `.project/assumptions.json` before advancing. Do not infer assumptions from prose.
