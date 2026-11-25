"""LAB-1523: the iris-tickets skill states the work-type rules and its eval scenarios cover both outcomes.
Run: python3 -m unittest scripts.tests.test_skill_iris_tickets -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "skills" / "iris-tickets" / "SKILL.md").read_text()
TEXT = re.sub(r"\s+", " ", RAW)
SCENARIOS = json.loads((ROOT / "evals" / "iris-tickets" / "scenarios.json").read_text())


class IrisTicketsSkill(unittest.TestCase):
    def test_frontmatter_is_name_and_description_only(self):
        head = RAW.split("---")[1]
        keys = [l.split(":")[0] for l in head.strip().splitlines()]
        self.assertEqual(keys, ["name", "description"])
        self.assertIn("name: iris-tickets", head)

    def test_always_sets_work_type(self):
        self.assertIn("**Always set `work_type`.**", TEXT)

    def test_interrupts_and_friction_are_unplanned_not_internal_projects(self):
        self.assertIn("Anything that interrupts planned work is `unplanned_work`", TEXT)
        self.assertIn("friction you pick up on the spot", TEXT)
        self.assertIn("not `internal_projects`", TEXT)

    def test_prevention_and_recurrence_are_not_claimed(self):
        self.assertIn("LAB-1524", TEXT)

    def test_scenarios_cover_unplanned_and_planned(self):
        expected = {s["expect_work_type"] for s in SCENARIOS}
        self.assertEqual(expected, {"unplanned_work", "internal_projects"})
        self.assertTrue(all(s["prompt"] and s["name"] for s in SCENARIOS))


if __name__ == "__main__":
    unittest.main()
