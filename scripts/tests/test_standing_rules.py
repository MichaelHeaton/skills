"""rules/standing-rules.md: every line names what enforces it, local enforcers exist, no ticket refs, and the
coordinator rules point to it. Run: python3 -m unittest scripts.tests.test_standing_rules -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "standing-rules.md"
TICKET = re.compile(r"\b(LAB|NEXUS|PRJ|OPS|IRIS)-\d+\b")
LOCAL = ("skills/", "scripts/", "roles/", "rules/", "docs/", "profiles/")


def rows():
    out = []
    for line in RULES.read_text().splitlines():
        if line.startswith("| ") and not line.startswith("| Goal") and not line.startswith("| ---"):
            cells = [c.strip() for c in line.strip("|").split(" | ")]
            out.append(cells)
    return out


class StandingRules(unittest.TestCase):
    def test_has_rows(self):
        self.assertGreater(len(rows()), 0)

    def test_every_row_has_goal_why_and_enforcer(self):
        for cells in rows():
            self.assertEqual(len(cells), 3, cells)
            for c in cells:
                self.assertTrue(c, cells)

    def test_local_enforcers_exist(self):
        for cells in rows():
            for path in re.findall(r"`([^`\s]+)`", cells[2]):
                if path.startswith(LOCAL):
                    self.assertTrue((ROOT / path).exists(), f"{path} named as an enforcer does not exist")

    def test_no_ticket_references(self):
        self.assertIsNone(TICKET.search(RULES.read_text()))

    def test_coordinator_rules_point_here(self):
        self.assertIn("standing-rules.md", (ROOT / "rules" / "coordinator-agent-rules.md").read_text())


if __name__ == "__main__":
    unittest.main()
