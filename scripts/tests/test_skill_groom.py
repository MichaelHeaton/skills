"""The groom skill keeps every check, names only listed reason classes, marks each check, and ends in one outcome; the
groomer role calls it instead of repeating it. Run: python3 -m unittest scripts.tests.test_skill_groom -v"""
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


def section(number):
    return re.search(rf"^### {number}\. .*?(?=^#{{2,3}} |\Z)", RAW, re.M | re.S).group(0)


def bullets(number):
    return [" ".join(b.split()) for b in re.split(r"^- ", section(number), flags=re.M)[1:]]


class GroomSkill(unittest.TestCase):
    def test_every_check_is_marked_checked_or_judgment(self):
        for number in (2, 3, 4, 5):
            for bullet in bullets(number):
                with self.subTest(step=number, check=bullet[:40]):
                    self.assertEqual(len(re.findall(r"\[(?:checked|judgment)\]", bullet)), 1)

    def test_every_ticket_type_has_its_own_check(self):
        self.assertEqual([re.match(r"\*\*(\w+)\.", b).group(1) for b in bullets(4)],
                         ["Code", "Bug", "Task", "Story", "Alert"])

    def test_a_second_repository_is_looked_for_in_three_places(self):
        self.assertIn("in the description, the criteria **and** the permissions", TEXT)
        self.assertIn('Every "if X, otherwise Y"', TEXT)

    def test_signals_carried_over_from_the_old_role_are_still_checked(self):
        decision = next(b for b in bullets(2) if b.startswith("**No open decision.**"))
        for signal in ("open wait", "`need-input`", "`Hand step: decide`", "not to build yet"):
            with self.subTest(signal=signal):
                self.assertIn(signal, decision)
        product = next(b for b in bullets(3) if b.startswith("**Product and repository.**"))
        self.assertIn("`repo/<name>` label", product)
        self.assertIn("only when they must be open together", " ".join(section(6).split()))

    def test_the_role_settles_where_the_skill_goes_past_its_access(self):
        self.assertIn("wait a minute and repeat it once", ROLE)
        self.assertIn("Never repeat a call that writes", ROLE)
        self.assertIn("this role may repeat a failed read once", ROLE)
        self.assertIn("**Priority.** You cannot change it", ROLE)

    def test_a_run_that_could_not_finish_has_its_own_first_line(self):
        self.assertIn("`groom: stopped: <one-line reason>`, which is not an outcome", TEXT)

    def test_decisions_are_looked_for_on_unlinked_tickets(self):
        self.assertIn("search ticket text for the repository's name and for the subject of any open question", TEXT)

    def test_an_answered_question_does_not_fail_the_next_grooming(self):
        self.assertIn("have the task say to take it off this ticket once answered", TEXT)

    def test_loops_are_followed_through_criteria_too(self):
        self.assertIn("**No loops.** Fails with class `needs a decision`", TEXT)
        self.assertIn("a loop even with no link showing it", TEXT)

    def test_what_could_cancel_the_work_is_checked_before_anything_is_filled(self):
        names = [re.match(r"\*\*([^*]+)\.\*\*", b).group(1) for b in bullets(2)]
        self.assertEqual(names, ["Still wanted", "Kept on purpose", "Matches the code", "No open decision", "No loops"])
        self.assertIn("take the first in this order: close, handed back, split, groomed", TEXT)

    def test_a_hand_back_opens_as_the_reason_classes_file_says(self):
        rules = (ROOT / "rules" / "reason-classes.md").read_text(encoding="utf-8")
        self.assertIn("hand-back: <class>: <one-line reason>", rules)
        self.assertIn("\nhand-back: <class>: <one-line reason>\n", RAW)

    def test_work_after_the_merge_does_not_block(self):
        self.assertRegex(TEXT, r"after the merge\*\* is a task linked as related, and it carries its own criterion")

    def test_never_a_person_wait_and_no_agent_ready_label(self):
        self.assertIn("Never set a wait on a person", TEXT)
        self.assertNotIn("agent-ready", TEXT)
        self.assertNotIn("agent-ready", ROLE)

    def test_the_role_calls_the_skill_and_repeats_no_check(self):
        self.assertIn("(../skills/groom/SKILL.md)", ROLE)
        for name in re.findall(r"^- \*\*([^*]+)\.\*\* Fails with", section(3), re.M):
            self.assertNotIn(f"**{name}.**", ROLE)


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
