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
AT_STAKE = (ROOT / "rules" / "at-stake.md").read_text(encoding="utf-8")
ISSUE_SKILL = " ".join((ROOT / "skills" / "iris-tickets" / "SKILL.md").read_text(encoding="utf-8").split())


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


class AtStakePart(unittest.TestCase):
    def test_the_skill_the_role_and_iris_tickets_link_the_one_description(self):
        for name, text in (("groom", TEXT), ("groomer", ROLE), ("iris-tickets", ISSUE_SKILL)):
            with self.subTest(name=name):
                self.assertIn("## At stake", text)
                self.assertIn("rules/at-stake.md", text)

    def test_the_conditions_are_written_out_in_one_file_only(self):
        conditions = re.findall(r"^[1-4]\. `[a-z]+`: (.+?)\.$", AT_STAKE, re.M)
        self.assertEqual(len(conditions), 4)
        for path in [*(ROOT / "skills").rglob("*.md"), *(ROOT / "roles").rglob("*.md")]:
            text = " ".join(path.read_text(encoding="utf-8").split())
            for condition in conditions:
                with self.subTest(file=str(path.relative_to(ROOT)), condition=condition):
                    self.assertNotIn(condition, text)

    def test_the_part_comes_before_the_approval_and_a_change_needs_a_new_one(self):
        self.assertIn("Write it before the ticket is approved", TEXT)
        self.assertIn("a change to it afterwards needs a new approval", TEXT)

    def test_a_groomer_that_cannot_write_descriptions_still_grooms(self):
        self.assertIn("A missing part is not a reason to hand the ticket back", ROLE)

    def test_scenarios_cover_an_access_change_and_a_text_fix(self):
        parts = {s["expect_at_stake"]: s for s in SCENARIOS if "expect_at_stake" in s}
        self.assertEqual(sorted(parts), ["1", "none"])
        self.assertIn("- 1 access:", parts["1"]["expect_part_has"])
        self.assertIn("## At stake\nnone", parts["none"]["expect_part_has"])
        for s in parts.values():
            self.assertEqual(s["at_stake_reference"], AT_STAKE)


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
