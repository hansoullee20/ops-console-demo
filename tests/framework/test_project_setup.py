import json
import tempfile
import unittest
from pathlib import Path

from scripts import project_setup


class ProjectSetupUnitTests(unittest.TestCase):
    def test_derive_name(self):
        self.assertEqual(project_setup.derive_name("Build a Small Useful App!"), "build-a-small-useful-app")

    def test_validate_answers_requires_core_fields(self):
        with self.assertRaises(ValueError):
            project_setup.validate_answers({"goal": "Only one answer"})

    def test_validate_answers_accepts_minimum_required(self):
        answers = project_setup.validate_answers(
            {
                "goal": "Build X",
                "problem": "Solve Y",
                "user": "User",
                "first_useful_result": "Result",
                "success": "Observable success",
            }
        )
        self.assertEqual(answers["goal"], "Build X")
        self.assertIn("constraints", answers)

    def test_validate_classification(self):
        value = project_setup.validate_classification(
            {
                "primary_profile": "application",
                "secondary_profiles": ["research-data-dashboard", "application"],
                "capabilities": ["frontend", "database", "frontend"],
            }
        )
        self.assertEqual(value["primary_profile"], "application")
        self.assertEqual(value["secondary_profiles"], ["research-data-dashboard"])
        self.assertEqual(value["capabilities"], ["frontend", "database"])

    def test_validate_classification_rejects_unknown(self):
        with self.assertRaises(ValueError):
            project_setup.validate_classification(
                {"primary_profile": "unknown", "secondary_profiles": [], "capabilities": []}
            )

    def test_parse_g0(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "g0.md"
            p.write_text("# Gate\n\nOutcome: READY_WITH_ASSUMPTIONS\n", encoding="utf-8")
            self.assertEqual(project_setup.parse_g0(p), "READY_WITH_ASSUMPTIONS")


if __name__ == "__main__":
    unittest.main()
