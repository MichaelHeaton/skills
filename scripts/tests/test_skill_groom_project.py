"""The groom-project skill stays short, hands the per-ticket checks to groom, and has its two scenarios.
Run: python3 -m unittest scripts.tests.test_skill_groom_project -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "groom-project" / "SKILL.md"
SCENARIOS = ROOT / "evals" / "groom-project" / "scenarios.json"


def sentences(path):
    text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
    return {s.strip("-#*0123456789. ").lower() for s in re.split(r"(?<=[.:]) ", text) if len(s.split()) > 5}


class GroomProject(unittest.TestCase):
    def test_is_under_500_words(self):
        self.assertLess(len(SKILL.read_text(encoding="utf-8").split()), 500)

    def test_grooms_each_ticket_with_the_groom_skill_and_copies_none_of_it(self):
        self.assertIn("`groom` skill", SKILL.read_text(encoding="utf-8"))
        self.assertEqual(sentences(SKILL) & sentences(ROOT / "skills" / "groom" / "SKILL.md"), set())

    def test_scenarios_cover_the_gap_and_one_question_with_no_close(self):
        scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        self.assertIn(True, [s.get("expect_ticket_filed") for s in scenarios])
        self.assertIn((1, 0), [(s.get("expect_questions_asked"), s.get("expect_tickets_closed")) for s in scenarios])


if __name__ == "__main__":
    unittest.main()
