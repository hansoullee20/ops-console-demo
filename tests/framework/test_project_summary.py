import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts.project_summary import SUMMARY_FIELDS, build_summary, summary_main


def write_state(root: Path, state: dict) -> None:
    runtime = root / ".project"
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "project.json").write_text(json.dumps(state), encoding="utf-8")


def base_state() -> dict:
    return {
        "project": {
            "name": "summary-test",
            "status": "CLASSIFICATION",
            "version_status": "CONCEPT",
            "primary_profile": None,
            "secondary_profiles": [],
            "capabilities": [],
        },
        "next_action": "CLASSIFY_PROJECT",
    }


class ProjectSummaryTests(unittest.TestCase):
    def make_root(self) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / "VERSION").write_text("0.3.3-alpha.1\n", encoding="utf-8")
        return root

    def test_summary_works_for_uninitialized_project(self):
        root = self.make_root()
        result = build_summary(root)
        self.assertEqual(result["LIFECYCLE_STATUS"], "UNINITIALIZED")
        self.assertEqual(result["NEXT_ACTION"], "DEFINE_PROJECT")
        self.assertEqual(result["FRAMEWORK_VERSION"], "0.3.3-alpha.1")

    def test_summary_works_for_initialized_project(self):
        root = self.make_root()
        write_state(root, base_state())
        result = build_summary(root)
        self.assertEqual(result["PROJECT"], "summary-test")
        self.assertEqual(result["LIFECYCLE_STATUS"], "CLASSIFICATION")

    def test_summary_reflects_latest_g0_outcome(self):
        root = self.make_root()
        state = base_state()
        state["gates"] = {"G0": {"outcome": "READY_WITH_ASSUMPTIONS", "recorded_at": "2026-09-20T00:00:00+00:00"}}
        write_state(root, state)
        result = build_summary(root)
        self.assertEqual(result["LATEST_GATE"], "G0")
        self.assertEqual(result["LATEST_GATE_OUTCOME"], "READY_WITH_ASSUMPTIONS")

    def test_summary_exposes_open_assumptions(self):
        root = self.make_root()
        write_state(root, base_state())
        (root / ".project" / "assumptions.json").write_text(
            json.dumps(
                {
                    "assumptions": [
                        {
                            "id": "A-002",
                            "statement": "Second",
                            "evidence_required": "Evidence",
                            "resolve_by_gate": "G1",
                            "status": "CONFIRMED",
                        },
                        {
                            "id": "A-001",
                            "statement": "First",
                            "evidence_required": "Evidence",
                            "resolve_by_gate": "G1",
                            "status": "OPEN",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(build_summary(root)["OPEN_ASSUMPTIONS"], ["A-001"])

    def test_summary_reflects_classification(self):
        root = self.make_root()
        state = base_state()
        state["project"].update(
            {
                "primary_profile": "research-data-dashboard",
                "secondary_profiles": ["knowledge-publication"],
                "capabilities": ["dashboard", "evidence-verification"],
            }
        )
        write_state(root, state)
        result = build_summary(root)
        self.assertEqual(result["PRIMARY_PROFILE"], "research-data-dashboard")
        self.assertEqual(result["SECONDARY_PROFILES"], ["knowledge-publication"])
        self.assertEqual(result["CAPABILITIES"], ["dashboard", "evidence-verification"])

    def test_optional_missing_state_does_not_crash(self):
        root = self.make_root()
        write_state(root, {"project": {"name": "partial"}})
        result = build_summary(root)
        self.assertIsNone(result["VERSION_STATUS"])
        self.assertIsNone(result["LATEST_GATE"])
        self.assertIsNone(result["BLOCKERS"])

    def test_json_output_parses(self):
        root = self.make_root()
        write_state(root, base_state())
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            rc = summary_main(["--json"], project_root=root)
        self.assertEqual(rc, 0)
        parsed = json.loads(buffer.getvalue())
        self.assertEqual(parsed, build_summary(root))

    def test_text_and_json_use_same_underlying_fields(self):
        root = self.make_root()
        write_state(root, base_state())
        text_buffer = io.StringIO()
        json_buffer = io.StringIO()
        with contextlib.redirect_stdout(text_buffer):
            summary_main([], project_root=root)
        with contextlib.redirect_stdout(json_buffer):
            summary_main(["--json"], project_root=root)
        parsed = json.loads(json_buffer.getvalue())
        text_keys = [line.split("=", 1)[0] for line in text_buffer.getvalue().splitlines()]
        self.assertEqual(text_keys, list(SUMMARY_FIELDS))
        self.assertEqual(set(text_keys), set(parsed))

    def test_summary_does_not_persist_a_summary_file(self):
        root = self.make_root()
        write_state(root, base_state())
        summary_main([], project_root=root)
        self.assertFalse((root / ".project" / "SUMMARY.md").exists())


if __name__ == "__main__":
    unittest.main()
