# Generator Flow

The generator is downstream of project definition. It must not invent the project goal or bypass G0.

## Inputs

After initialization, read:

1. `.project/project.json` — canonical runtime project state;
2. `.project/INTAKE.md` — project intake;
3. `.project/research/PREPLANNING_REPORT.md` — pre-planning evidence;
4. `.project/gates/G0.md` — G0 outcome;
5. `.project/classification.json` — selected profile(s) and capabilities;
6. `.project/PROJECT_CHARTER.md` — project charter.

## Resolution

Resolve in this order:

```text
project definition
      ↓
primary/secondary profiles
      ↓
capabilities
      ↓
failure surfaces → testing
      ↓
risk → security posture
      ↓
minimum justified rooms
      ↓
project scaffold
```

Folders do not automatically create rooms. Optional infrastructure must not be generated merely because the framework supports it.
