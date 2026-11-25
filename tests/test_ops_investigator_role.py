"""Guards for roles/ops-investigator.md. Run: python3 -m unittest discover -s tests -v"""
import unittest
from pathlib import Path

ROLE = (Path(__file__).resolve().parent.parent / "roles" / "ops-investigator.md").read_text(encoding="utf-8")


class OpsInvestigatorRole(unittest.TestCase):
    def test_secrets_excluded_from_kubectl(self):
        self.assertIn("Never read `secrets`", ROLE)
        self.assertIn("excluding `secrets`", ROLE)

    def test_redacts_before_writing_to_iris(self):
        self.assertIn("Redact any credential-looking value", ROLE)

    def test_single_findings_comment_after_followup(self):
        self.assertIn("the one comment rule 12 allows", ROLE)

    def test_next_step_always_has_follow_up_or_wait(self):
        self.assertNotIn("nothing needed", ROLE)
        self.assertIn("still sets a person wait", ROLE)


if __name__ == "__main__":
    unittest.main()
