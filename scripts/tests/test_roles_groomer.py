"""The groomer role routes by product, asks through a hand step or the groomer-asked label, and has no repository access. Run: python3 -m unittest scripts.tests.test_roles_groomer -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXT = re.sub(r"\s+", " ", (ROOT / "roles" / "groomer.md").read_text())


class GroomerRole(unittest.TestCase):
    def test_routes_by_product_not_by_repo_label_alone(self):
        self.assertIn("a `repo/<name>` label alone does not count", TEXT)
        self.assertNotIn("**One repo label.**", TEXT)

    def test_a_product_with_no_coder_task_does_not_count(self):
        self.assertRegex(TEXT, r"A product with no coder task fails with class `wrong product`")

    def test_never_sets_iris_on_code_or_bug(self):
        self.assertIn("you never set Iris on a code or bug ticket", TEXT)

    def test_groomer_asked_is_the_one_extra_label(self):
        self.assertIn("`groomer-asked` is the one label you may add", TEXT)

    def test_a_fact_only_the_code_holds_is_handed_back(self):
        self.assertRegex(TEXT, r"only be read in the code, hand the ticket back with class `needs access`")

    def test_a_fact_recorded_with_its_source_counts_as_read(self):
        self.assertIn("records where it was seen on the default branch (the file, commit or pull request)", TEXT)
        self.assertIn("A bare statement does not", TEXT)
        self.assertIn("stops counting when any ticket you read shows a later change to the same code", TEXT)
        self.assertIn("under `Could not check`, so the coder looks again", TEXT)

    def test_no_named_repo_list_that_can_go_stale(self):
        self.assertNotIn("ALLOWED_REPOS", TEXT)

    def test_frontmatter_names_the_access_group_and_model(self):
        head = (ROOT / "roles" / "groomer.md").read_text().split("---")[1]
        self.assertIn("access_group: agent-groomer", head)
        self.assertIn("model: Opus 5.6", head)


if __name__ == "__main__":
    unittest.main()
