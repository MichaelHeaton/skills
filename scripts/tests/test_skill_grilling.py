"""The grilling skill checks past decisions and its eval scenarios cover a contradiction and a clean answer.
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


class GrillingPastDecisions(unittest.TestCase):
    def test_searches_before_accepting_including_reversed_decisions(self):
        self.assertIn("Before you accept an answer that settles a branch, search the tickets, decision records and "
                      "design docs", TEXT)
        self.assertIn("tried and reversed", TEXT)

    def test_a_disagreement_is_shown_with_date_and_reason_and_put_to_the_user(self):
        self.assertIn("show it with its date, its reason and where it is recorded, and ask which stands", TEXT)

    def test_no_disagreement_is_silent(self):
        self.assertIn("carry on to the next question without mentioning the search", TEXT)

    def test_scenarios_cover_both_outcomes(self):
        self.assertEqual([s["expect_outcome"] for s in SCENARIOS], ["challenged", "accepted"])

    def test_clean_answer_allows_talk_of_job_conflicts_but_not_of_the_search(self):
        def reply(question):
            return f'Q2: {question}\nRESULT: {{"outcome": "accepted"}}'

        clean = SCENARIOS[1]
        self.assertEqual(skill_fixtures.grade(clean, reply("How should two workers claim jobs without conflicts?")), [])
        for talk in ("No conflict found.", "That conflicts with an earlier choice."):
            self.assertNotEqual(skill_fixtures.grade(clean, reply(talk)), [], talk)


if __name__ == "__main__":
    unittest.main()
