from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
runtime = ROOT / ".project" / "project.json"

if runtime.exists():
    state = json.loads(runtime.read_text(encoding="utf-8"))
    project = state.get("project", {})
    print("project.name =", project.get("name") or "UNKNOWN")
    print("project.status =", project.get("status") or "UNKNOWN")
    print("project.version_status =", project.get("version_status") or "UNKNOWN")
    print("next_action =", state.get("next_action") or "UNKNOWN")
else:
    p = ROOT / "project.yaml"
    text = p.read_text(encoding="utf-8")
    status = re.search(r"^\s*status:\s*([A-Z_]+)\s*$", text, re.M)
    next_action = re.search(r"^next_action:\s*([A-Z_]+)\s*$", text, re.M)
    print("project.status =", status.group(1) if status else "UNKNOWN")
    print("next_action =", next_action.group(1) if next_action else "UNKNOWN")
