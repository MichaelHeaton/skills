"""The check-in and session-close skills point at each other and at grilling, and carry the names other text relies on.
Run: python3 -m unittest scripts.tests.test_skill_check_in -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def skill(name):
    head, body = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)
    return head, re.sub(r"\s+", " ", body)


class CheckInAndSessionClose(unittest.TestCase):
    def test_each_description_names_the_skill_for_the_other_case(self):
        check_in, close, grilling = (skill(n)[0] for n in ("check-in", "session-close", "grilling"))
        self.assertIn("use session-close", check_in)
        self.assertIn("use grilling", check_in)
        self.assertIn("use check-in", close)
        self.assertIn("gap analysis of a plan or design", grilling)

    def test_skills_they_use_are_named(self):
        self.assertIn("`grilling`", skill("check-in")[1])
        self.assertIn("`check-in`", skill("session-close")[1])

    def test_close_out_lines_and_verdict(self):
        body = skill("session-close")[1]
        for line in ("Done:", "Tried and failed:", "Open:", "Not saved:", "Next step:", "`Safe to close.`", "`Not yet: "):
            with self.subTest(line):
                self.assertIn(line, body)

    def test_stay_short(self):
        for name in ("check-in", "session-close"):
            with self.subTest(name):
                self.assertLess(len(skill(name)[1].split()), 600)

    def test_scenarios_cover_the_promises(self):
        def keys(name):
            return {k for s in json.loads((ROOT / "evals" / name / "scenarios.json").read_text()) for k in s}

        self.assertLessEqual({"expect_open_questions", "expect_waits_on_user"}, keys("check-in"))
        self.assertLessEqual({"expect_safe", "expect_output_lacks", "expect_first_action"}, keys("session-close"))


if __name__ == "__main__":
    unittest.main()
