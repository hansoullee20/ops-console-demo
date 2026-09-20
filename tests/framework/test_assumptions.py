import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from scripts import assumptions, project_setup


def state_at_g0() -> dict:
    return {
        "framework": {"name": "project-operating-template", "version": "test"},
        "project": {
            "name": "assumption-test",
            "status": "G0",
            "version_status": "CONCEPT",
            "primary_profile": None,
            "secondary_profiles": [],
            "capabilities": [],
        },
        "next_action": "RUN_G0",
        "research_cycle": 1,
        "created_at": "2026-09-20T00:00:00+00:00",
        "updated_at": "2026-09-20T00:00:00+00:00",
        "history": [],
    }


def valid_record() -> dict:
    return {
        "assumptions": [
            {
                "id": "A-001",
                "statement": "The pilot input remains available.",
                "evidence_required": "Confirm one representative input at G1.",
                "resolve_by_gate": "G1",
                "status": "OPEN",
            }
        ]
    }


class AssumptionValidationTests(unittest.TestCase):
    def test_empty_assumption_list_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            assumptions.validate_assumptions({"assumptions": []})

    def test_malformed_assumption_rejected(self):
        record = valid_record()
        del record["assumptions"][0]["evidence_required"]
        with self.assertRaisesRegex(ValueError, "evidence_required"):
            assumptions.validate_assumptions(record)

    def test_duplicate_assumption_ids_rejected(self):
        record = valid_record()
        record["assumptions"].append(dict(record["assumptions"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            assumptions.validate_assumptions(record)

    def test_unknown_status_rejected(self):
        record = valid_record()
        record["assumptions"][0]["status"] = "MAYBE"
        with self.assertRaisesRegex(ValueError, "status must be"):
            assumptions.validate_assumptions(record)


class G0AssumptionTransitionTests(unittest.TestCase):
    def run_advance(self, outcome: str, record: dict | None) -> tuple[int, dict, bool]:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        runtime = Path(temp.name) / ".project"
        gates = runtime / "gates"
        gates.mkdir(parents=True)
        state_path = runtime / "project.json"
        next_path = runtime / "NEXT.md"
        assumptions_path = runtime / "assumptions.json"
        state_path.write_text(json.dumps(state_at_g0()), encoding="utf-8")
        (gates / "G0.md").write_text(f"# G0\n\nOutcome: {outcome}\n", encoding="utf-8")
        if record is not None:
            assumptions_path.write_text(json.dumps(record), encoding="utf-8")

        with mock.patch.multiple(
            project_setup,
            ROOT=Path(temp.name),
            RUNTIME=runtime,
            STATE_PATH=state_path,
            NEXT_MD=next_path,
            ASSUMPTIONS_JSON=assumptions_path,
        ):
            with redirect_stdout(StringIO()):
                rc = project_setup.advance()
            state = json.loads(state_path.read_text(encoding="utf-8"))
            open_ids = assumptions.open_assumption_ids(assumptions.load_assumptions(assumptions_path)) if assumptions_path.exists() and record else []
        return rc, state, assumptions_path.exists() and open_ids == ["A-001"]

    def test_ready_advances_without_assumptions(self):
        rc, state, exists = self.run_advance("READY", None)
        self.assertEqual(rc, 0)
        self.assertEqual(state["project"]["status"], "CLASSIFICATION")
        self.assertFalse(exists)

    def test_ready_with_assumptions_missing_record_cannot_advance(self):
        rc, state, _ = self.run_advance("READY_WITH_ASSUMPTIONS", None)
        self.assertEqual(rc, 2)
        self.assertEqual(state["project"]["status"], "G0")
        self.assertNotIn("gates", state)

    def test_ready_with_assumptions_valid_record_advances_and_persists(self):
        rc, state, persisted = self.run_advance("READY_WITH_ASSUMPTIONS", valid_record())
        self.assertEqual(rc, 0)
        self.assertEqual(state["project"]["status"], "CLASSIFICATION")
        self.assertEqual(state["gates"]["G0"]["outcome"], "READY_WITH_ASSUMPTIONS")
        self.assertTrue(persisted)


if __name__ == "__main__":
    unittest.main()
