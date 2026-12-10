"""NEXUS-1920: the groomer routes by product, sets exactly one outcome, and never adds agent-ready with an open
question. Run: python3 -m unittest scripts.tests.test_roles_groomer -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT = re.sub(r"\s+", " ", (ROOT / "roles" / "groomer.md").read_text())


class GroomerRole(unittest.TestCase):
    def test_routes_by_product_not_by_repo_label_alone(self):
        self.assertIn("**Product and repository.**", TEXT)
        self.assertNotIn("**One repo label.**", TEXT)

    def test_a_product_with_no_coder_task_does_not_count(self):
        self.assertRegex(TEXT, r"A product with no coder task .* does not count")

    def test_never_sets_iris_on_code_or_bug(self):
        self.assertIn("you never set Iris on a code or bug ticket", TEXT)

    def test_asked_ticket_gets_groomer_asked_and_no_agent_ready(self):
        self.assertIn("Add the label `groomer-asked`", TEXT)
        self.assertIn("Never hand a ticket back and add `agent-ready` on the same ticket in one run", TEXT)
        self.assertNotIn("Never set a wait and add `agent-ready`", TEXT)

    def test_frontmatter_names_the_access_group_and_model(self):
        head = (ROOT / "roles" / "groomer.md").read_text().split("---")[1]
        self.assertIn("access_group: agent-groomer", head)
        self.assertIn("model: Opus 5.5", head)


if __name__ == "__main__":
    unittest.main()
