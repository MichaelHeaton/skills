"""The grilling skill names what other tools and skills rely on, and its scenarios cover the past-decision check.
Run: python3 -m unittest scripts.tests.test_skill_grilling -v"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import skill_fixtures  # noqa: E402

TEXT = re.sub(r"\s+", " ", (ROOT / "skills" / "grilling" / "SKILL.md").read_text())
SCENARIOS = json.loads((ROOT / "evals" / "grilling" / "scenarios.json").read_text())


class Grilling(unittest.TestCase):
    def test_names_the_button_tool_the_form_and_the_glossary_skill(self):
        for name in ("`AskUserQuestion`", "❓ **Q<n>**", "➡️", "`domain-modeling`"):
            self.assertIn(name, TEXT)

    def test_grounds_a_ticket_session_in_its_criteria_and_scope(self):
        self.assertIn("ground the questions in its acceptance criteria and scope", TEXT)

    def test_scenarios_cover_the_word_limit_and_the_record(self):
        self.assertIn(100, [s.get("expect_reply_max_words") for s in SCENARIOS])
        self.assertIn("docs/queue-design.md", [s.get("expect_written_to") for s in SCENARIOS])

    def test_stays_short(self):
        self.assertLess(len(TEXT.split()), 450)

    def test_scenarios_cover_both_outcomes_of_the_past_decision_check(self):
        self.assertEqual({s["expect_outcome"] for s in SCENARIOS if "expect_outcome" in s}, {"challenged", "accepted"})

    def test_clean_answer_allows_talk_of_job_conflicts_but_not_of_the_search(self):
        def reply(question):
            return f'Q2: {question}\nRESULT: {{"outcome": "accepted"}}'

        clean = SCENARIOS[1]
        self.assertEqual(skill_fixtures.grade(clean, reply("How should two workers claim jobs without conflicts?")), [])
        for talk in ("No conflict found.", "That conflicts with an earlier choice."):
            self.assertNotEqual(skill_fixtures.grade(clean, reply(talk)), [], talk)


if __name__ == "__main__":
    unittest.main()
