# Execution Authority Model

## Purpose

Project authority, task ownership, execution capability, execution environment, evidence return, and verification authority are separate concepts.

They may be held by the same actor for simple work, but the framework must not assume that they are identical.

## Roles

### Authority Owner

The Control function or specialist room that owns the task scope, acceptance criteria, and responsibility for the result. Delegating execution does not transfer ownership.

### Execution Agent

The human, AI session, terminal session, automation, or other worker that performs the authorized action. An execution agent may act only inside the delegated scope and environment.

### Execution Environment

The concrete authorized execution context. Depending on the task, this may include host/server/container, repository, worktree, branch, base SHA, toolchain, runtime, or environment identifier.

Environment fields are optional unless the task depends on a specific environment.

### Evidence Return Path

The explicit destination and protocol by which the execution agent returns implementation/test evidence to the authority owner.

### Verification Authority

The room or Control function permitted to accept the evidence and promote task/project state. Execution alone does not grant verification authority.

## Invariants

1. Delegation of execution does not transfer task ownership.
2. Lack of environment access is an execution blocker, not an automatic authority reassignment.
3. An execution agent must not change scope, branch, worktree, or base revision outside its authorization without approval.
4. Execution evidence must identify the work actually performed and, when applicable, the environment, branch, commit/SHA, commands, tests, and changed files.
5. The authority owner reviews returned evidence before representing the task as complete unless a separate verification owner is explicitly authorized.
6. A task may use the same actor for owner, executor, and verifier only when project governance permits it.
7. Credentials and secrets are never embedded in execution handoffs; only approved references may be passed.
8. Environment-bound fields should remain absent for tasks that do not need them.

## Delegated execution flow

\`\`\`text
00 Control
    ↓
Authority Owner / Specialist Room
    ↓ execution delegation
Execution Agent
    ↓
Authorized Environment
    ↓ implementation + tests + evidence
Authority Owner
    ↓ review
Verification Authority
    ↓
00 Control / canonical state promotion
\`\`\`

## Blocked execution

If the authority owner cannot access the authorized environment:

- preserve ownership;
- mark the task execution-blocked;
- delegate to an authorized execution agent or obtain the required environment;
- return evidence through the declared evidence path;
- do not silently execute in an unapproved repository/worktree/branch.

## Relationship to rooms

Rooms define durable responsibility and authority boundaries. Execution environments are operational resources. They may be ephemeral and may not correspond one-to-one with rooms.
