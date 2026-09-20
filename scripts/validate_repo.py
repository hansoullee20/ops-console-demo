from pathlib import Path
import json
import subprocess
import sys

from workspace_safety import assert_project_root_isolated

ROOT = Path(__file__).resolve().parents[1]
required = [
    "README.md",
    "VERSION",
    "project.yaml",
    "start.py",
    "AI_START_HERE.md",
    "AGENTS.md",
    "CLAUDE.md",
    "framework/PROJECT_OPERATING_FRAMEWORK.md",
    "framework/EXECUTION_AUTHORITY_MODEL.md",
    "lifecycle/LIFECYCLE.md",
    "bootstrap/PROJECT_INTAKE.md",
    "bootstrap/PREPLANNING_RESEARCH.md",
    "bootstrap/PROJECT_CLASSIFICATION.md",
    "bootstrap/questions/universal.json",
    "gates/G0_PROJECT_DEFINITION.md",
    "gates/G1_PILOT_READINESS.md",
    "gates/G2_PILOT_VALIDATION.md",
    "gates/G3_RELEASE_MILESTONE.md",
    "pilot/MDP.md",
    "protocols/TEAM_SYNC.yaml",
    "protocols/COMPLEXITY_GATE.yaml",
    "protocols/EXECUTION_DELEGATION.yaml",
    "protocols/CONTROL_TO_CONTROL.yaml",
    "dashboard/TOKEN_CONTEXT_EFFICIENCY.md",
    "security/SECURITY_LIFECYCLE.md",
    "testing/TEST_STRATEGY.md",
    "scripts/project_setup.py",
    "scripts/create_project.py",
    "scripts/workspace_safety.py",
    "tests/framework/test_project_setup.py",
    "tests/framework/test_workspace_safety.py",
    "docs/REPOSITORY_STRUCTURE.md",
    "docs/PROJECT_CREATION_SAFETY.md",
    "docs/migrations/0.3.1-alpha.1.md",
    "repository-boundaries.json",
]
missing = [p for p in required if not (ROOT / p).exists()]
if missing:
    print("Missing required files:")
    for p in missing:
        print(" -", p)
    sys.exit(1)

try:
    questions = json.loads((ROOT / "bootstrap/questions/universal.json").read_text(encoding="utf-8"))
except Exception as exc:
    print("Invalid bootstrap/questions/universal.json:", exc)
    sys.exit(1)
if not questions.get("questions"):
    print("Universal intake question set is empty.")
    sys.exit(1)

try:
    boundary_policy = json.loads((ROOT / "repository-boundaries.json").read_text(encoding="utf-8"))
    allowed_nested = set(boundary_policy.get("allowed_nested_git_paths", []))
except Exception as exc:
    print("Invalid repository-boundaries.json:", exc)
    sys.exit(1)

nested_violations = []
root_git = ROOT / ".git"
for git_path in ROOT.rglob(".git"):
    if git_path == root_git:
        continue
    rel_parent = git_path.parent.relative_to(ROOT).as_posix()
    if rel_parent not in allowed_nested:
        nested_violations.append(rel_parent)

if nested_violations:
    print("Unapproved nested Git metadata detected:")
    for p in sorted(set(nested_violations)):
        print(" -", p)
    print("Nested repositories are prohibited unless explicitly authorized in repository-boundaries.json.")
    sys.exit(1)

try:
    assert_project_root_isolated(ROOT)
except RuntimeError as exc:
    print(f"Repository parent-boundary violation: {exc}")
    sys.exit(1)

runtime_state = ROOT / ".project/project.json"
if runtime_state.exists():
    print("Warning: .project/project.json exists. This checkout is an instantiated project, not a pristine template.")

proc = subprocess.run(
    [sys.executable, str(ROOT / "start.py"), "status"],
    cwd=ROOT,
    text=True,
    capture_output=True,
)
if proc.returncode != 0:
    print("Startup status check failed:")
    print(proc.stdout)
    print(proc.stderr)
    sys.exit(1)

print(f"Repository structure OK ({len(required)} required files present).")
print("Repository boundary check OK.")
print("Startup command OK.")
