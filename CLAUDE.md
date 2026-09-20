# Claude Project Instructions

Never create or clone a template-derived project inside another project's Git repository/worktree. For new-repository creation, follow `docs/PROJECT_CREATION_SAFETY.md`.

Before substantive project work, run `python3 start.py status`.

If `UNINITIALIZED`, follow `AI_START_HERE.md` and initialize the project before implementation.
If initialized, read `.project/NEXT.md` and continue from the current lifecycle state.

Treat `.project/project.json` as canonical runtime project state after initialization. Treat `framework/PROJECT_OPERATING_FRAMEWORK.md` as the canonical framework specification.

Do not skip project/security gates, invent evidence, or ask the user to repeat information already recorded in project state or repository artifacts.
