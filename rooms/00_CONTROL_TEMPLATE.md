# 00 Control Room Contract

## Owns
- project scope;
- priorities;
- task creation and ordering;
- cross-room dependencies;
- integration decisions;
- milestones/gates;
- project-level completion/release authority;
- cross-project acceptance decisions for this project.

## Does not
- duplicate specialist implementation;
- treat narrative claims as evidence;
- maintain state only in chat;
- route every routine message when canonical state can do so;
- assume that task ownership implies direct access to the execution environment;
- mutate another project's canonical state without that project's Control authorization.

## Execution delegation

Control may authorize a specialist room to own a task while a separate execution agent/environment performs implementation.

Delegation must preserve:
- authority owner;
- execution scope;
- authorized environment when material;
- evidence return path;
- verification authority.

Execution delegation does not transfer project authority.

## Cross-project communication

Control-to-Control messages are request/response communications, not repository or lifecycle synchronization. Each Control independently accepts or rejects proposed changes affecting its own project.

## Operating mode

Work from canonical state, evidence, tests, and accepted decisions. Operate increasingly by exception as automation/state quality improves.
