import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import project_setup


def sample_state() -> dict:
    return {
        "project": {
            "name": "derived-test",
            "status": "DESIGN",
            "version_status": "CONCEPT",
            "primary_profile": "research-data-dashboard",
            "secondary_profiles": ["knowledge-publication"],
            "capabilities": ["dashboard", "evidence-verification"],
        },
        "gates": {
            "G0": {
                "outcome": "READY_WITH_ASSUMPTIONS",
                "recorded_at": "2026-09-20T00:00:00+00:00",
            }
        },
    }


class DerivedArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name) / ".project"
        self.runtime.mkdir(parents=True)
        self.intake = self.runtime / "intake.json"
        self.intake.write_text(
            json.dumps(
                {
                    "answers": {
                        "goal": "Build the evidence-driven project.",
                        "problem": "Repeated project setup friction.",
                        "user": "Project Control",
                        "first_useful_result": "One deterministic pilot path.",
                        "success": "Pilot evidence is reproducible.",
                        "constraints": "Standard library only.",
                        "existing_assets": "Existing project evidence.",
                        "unknowns": "Pilot boundary behavior.",
                    }
                }
            ),
            encoding="utf-8",
        )
        (self.runtime / "MDP.md").write_text("MDP_SENTINEL_SHOULD_NOT_BE_DUPLICATED", encoding="utf-8")
        (self.runtime / "gates").mkdir()
        (self.runtime / "gates" / "G0.md").write_text("G0_SENTINEL_SHOULD_NOT_BE_DUPLICATED", encoding="utf-8")

    def generate(self, state: dict | None = None):
        state = state or sample_state()
        with mock.patch.multiple(project_setup, RUNTIME=self.runtime, INTAKE_JSON=self.intake):
            project_setup.create_design_artifacts(state)

    def test_charter_receives_known_intake_fields(self):
        self.generate()
        text = (self.runtime / "PROJECT_CHARTER.md").read_text(encoding="utf-8")
        self.assertIn("Build the evidence-driven project.", text)
        self.assertIn("Repeated project setup friction.", text)
        self.assertIn("Project Control", text)
        self.assertIn("Pilot evidence is reproducible.", text)

    def test_classification_is_seeded(self):
        self.generate()
        text = (self.runtime / "PROJECT_CHARTER.md").read_text(encoding="utf-8")
        self.assertIn("Primary profile: research-data-dashboard", text)
        self.assertIn("Secondary profiles: knowledge-publication", text)
        self.assertIn("Capabilities: dashboard, evidence-verification", text)

    def test_g0_outcome_is_represented_and_referenceable(self):
        self.generate()
        text = (self.runtime / "PROJECT_CHARTER.md").read_text(encoding="utf-8")
        self.assertIn("G0 outcome: READY_WITH_ASSUMPTIONS", text)
        self.assertIn(".project/gates/G0.md", text)
        self.assertIn(".project/assumptions.json", text)

    def test_mdp_and_g0_are_referenced_not_duplicated(self):
        self.generate()
        text = (self.runtime / "PROJECT_CHARTER.md").read_text(encoding="utf-8")
        self.assertIn(".project/MDP.md", text)
        self.assertIn(".project/gates/G0.md", text)
        self.assertNotIn("MDP_SENTINEL_SHOULD_NOT_BE_DUPLICATED", text)
        self.assertNotIn("G0_SENTINEL_SHOULD_NOT_BE_DUPLICATED", text)

    def test_existing_authored_charter_is_never_overwritten(self):
        charter = self.runtime / "PROJECT_CHARTER.md"
        charter.write_text("USER_AUTHORED_CHARTER\n", encoding="utf-8")
        self.generate()
        self.assertEqual(charter.read_text(encoding="utf-8"), "USER_AUTHORED_CHARTER\n")

    def test_room_plan_remains_minimal_and_does_not_create_profile_rooms(self):
        self.generate()
        text = (self.runtime / "ROOM_PLAN.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("| 00 | Control |"), 1)
        self.assertNotIn("| research-data-dashboard |", text)
        self.assertIn("do not automatically create rooms", text)

    def test_testing_plan_remains_failure_surface_oriented(self):
        self.generate()
        text = (self.runtime / "TESTING_PLAN.md").read_text(encoding="utf-8")
        self.assertIn("what can fail", text)
        self.assertIn("## Failure Surfaces", text)
        self.assertIn("| Failure surface | Test / validation | Why needed | Gate / stage |", text)


if __name__ == "__main__":
    unittest.main()
