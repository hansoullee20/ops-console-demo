# Authority Model

Default precedence:
1. accepted code, tests, and verified outputs;
2. structured canonical project state;
3. accepted decision records;
4. canonical project documentation;
5. active task/evidence records;
6. room outputs;
7. chat history.

Control owns scope, priorities, task ordering, integration decisions, milestones, and project-level completion. Specialist rooms may make decisions only inside their delegated authority. Dashboard does not decide state.

## Authority is not execution

The framework distinguishes:

- authority owner;
- execution agent;
- execution environment;
- evidence return path;
- verification authority.

A room can own a task even when another human, AI session, terminal, remote worker, or automation performs the implementation.

Execution delegation does not transfer ownership or verification authority.

See \`framework/EXECUTION_AUTHORITY_MODEL.md\`.

## Cross-project authority

Each project Control Room governs only its own project unless an explicit cross-project authorization says otherwise.

Control-to-Control communication is advisory/request-response by default. It does not synchronize repositories, lifecycle states, decisions, or release status automatically.

See \`protocols/CONTROL_TO_CONTROL.yaml\`.
