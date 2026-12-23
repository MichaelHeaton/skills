"""Every role runs on Opus 5.6 or Sonnet 5.6, and its text names the same model as its front matter.
Run: python3 -m unittest scripts.tests.test_roles_models -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLES = {
    "coder": "Sonnet 5.6",
    "groomer": "Opus 5.6",
    "ops-investigator": "Opus 5.6",
    "pr-reviewer": "Sonnet 5.6",
    "qa": "Sonnet 5.6",
    "update-evaluator": "Sonnet 5.6",
}
NAMED_IN_TEXT = ("groomer", "pr-reviewer", "qa")


class RoleModels(unittest.TestCase):
    def test_every_role_is_listed(self):
        found = {p.stem for p in (ROOT / "roles").glob("*.md") if "\naccess_group:" in p.read_text()}
        self.assertEqual(found, set(ROLES))

    def test_front_matter_and_text_agree(self):
        for role, model in ROLES.items():
            with self.subTest(role=role):
                _, head, body = (ROOT / "roles" / f"{role}.md").read_text().split("---\n", 2)
                self.assertIn(f"\nmodel: {model}\n", head)
                named = re.search(r"^Model: (\w+ [\d.]+\d)", body, re.M)
                if role in NAMED_IN_TEXT:
                    self.assertIsNotNone(named, f"roles/{role}.md has no Model: line that names a model")
                if named:
                    self.assertEqual(named.group(1), model)

    def test_coder_routine_names_the_same_model(self):
        head = (ROOT / "profiles" / "routines" / "coder.md").read_text().split("---\n")[1]
        self.assertIn("model: claude-sonnet-5-6\n", head)


if __name__ == "__main__":
    unittest.main()
