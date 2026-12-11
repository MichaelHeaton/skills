"""LAB-2466: the API PR reviewer runs on Sonnet 5.5; the role file, the managed-agent profile and its README name the
same model, and the scheduled routine stays on Opus 5.5.
Run: python3 -m unittest scripts.tests.test_roles_pr_reviewer_model -v"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def frontmatter(path):
    return (ROOT / path).read_text().split("---")[1]


class PrReviewerModel(unittest.TestCase):
    def test_role_frontmatter_is_sonnet(self):
        self.assertIn("model: Sonnet 5.5", frontmatter("roles/pr-reviewer.md"))

    def test_managed_agent_profile_is_sonnet(self):
        self.assertIn("model: claude-sonnet-5-5", frontmatter("profiles/managed-agents/agents/pr-reviewer.md"))

    def test_managed_agents_readme_row_is_sonnet(self):
        text = (ROOT / "profiles" / "managed-agents" / "README.md").read_text()
        self.assertIn("| The PR reviewer: Sonnet 5.5,", text)

    def test_scheduled_routine_stays_on_opus(self):
        self.assertIn("model: claude-opus-5-5", frontmatter("profiles/routines/pr-reviewer.md"))


if __name__ == "__main__":
    unittest.main()
