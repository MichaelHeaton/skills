"""The groom skill keeps the names other tools and roles rely on, stays short and ends in one outcome; the groomer role
calls it. Run: python3 -m unittest scripts.tests.test_skill_groom -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "skills" / "groom" / "SKILL.md").read_text(encoding="utf-8")
TEXT = " ".join(RAW.split())
ROLE = " ".join((ROOT / "roles" / "groomer.md").read_text(encoding="utf-8").split())
SCENARIOS = json.loads((ROOT / "evals" / "groom" / "scenarios.json").read_text(encoding="utf-8"))
OUTCOMES = {"groomed", "split", "handed back", "close"}


class GroomSkill(unittest.TestCase):
    """The names, labels and first lines other tools and roles read. What a groomer decides is tested by evals/groom."""

    def test_comment_first_lines(self):
        rules = (ROOT / "rules" / "reason-classes.md").read_text(encoding="utf-8")
        self.assertIn("hand-back: <class>: <one-line reason>", rules)
        for line in ("groom: groomed", "groom: close as <completed|cancelled|duplicate|wont_do>: <one-line reason>",
                     "hand-back: <class>: <one-line reason>", "groom: stopped: <one-line reason>"):
            with self.subTest(line=line):
                self.assertIn(f"\n{line}\n", RAW)

    def test_labels_and_task_titles(self):
        for name in ("`need-input`", "`groomer-asked`", "`Hand step: <what> for <REF>`",
                     "`Hand step: decide <question> for <REF>`"):
            with self.subTest(name=name):
                self.assertIn(name, TEXT)
        self.assertNotIn("agent-ready", TEXT)
        self.assertNotIn("agent-ready", ROLE)

    def test_outcomes_are_listed_in_the_order_they_win(self):
        self.assertEqual(re.findall(r"^- \*\*(close|handed back|split|groomed)\*\*:", RAW, re.M),
                         ["close", "handed back", "split", "groomed"])
        self.assertIn("take the first in that order", TEXT)

    def test_never_a_person_wait(self):
        self.assertIn("Never set a wait on a person", TEXT)

    def test_a_stack_is_the_exception_and_the_parent_says_what_it_costs(self):
        self.assertIn("only when they must be open together and change the same files", TEXT)
        self.assertIn("a stack turns auto-merge off", TEXT)

    def test_the_skill_stays_short(self):
        self.assertLess(len(RAW.split()), 1200, "cut something, or move it into scripts/groom_check.py")

    def test_the_role_settles_where_the_skill_goes_past_its_access(self):
        self.assertIn("(../skills/groom/SKILL.md)", ROLE)
        self.assertIn("wait a minute and repeat it once", ROLE)
        self.assertIn("Never repeat a call that writes", ROLE)
        self.assertIn("this role may repeat a failed read once", ROLE)
        self.assertIn("**Priority.** You cannot change it", ROLE)


class GroomScenarios(unittest.TestCase):
    def test_the_readme_names_every_role_eval_folder(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for folder in sorted((ROOT / "evals").iterdir()):
            if (ROOT / "roles" / f"{folder.name}.md").exists() and not (ROOT / "skills" / folder.name).exists():
                with self.subTest(folder=folder.name):
                    self.assertIn(f"`evals/{folder.name}`", readme)

    def test_outcomes_are_the_four_the_skill_has(self):
        for s in SCENARIOS:
            with self.subTest(scenario=s["name"]):
                self.assertIn(s.get("expect_outcome", "groomed"), OUTCOMES)

    def test_a_loop_and_a_hidden_second_repository_are_covered(self):
        self.assertTrue(any(s.get("expect_loop_found") for s in SCENARIOS))
        self.assertTrue(any(s.get("expect_reason_class") == "more than one repo" for s in SCENARIOS))


if __name__ == "__main__":
    unittest.main()
