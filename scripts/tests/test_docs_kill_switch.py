"""The design notes and the inventory say plainly that the headless runner still reads the previous kill switch.
Run: python3 -m unittest scripts.tests.test_docs_kill_switch -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def flat(rel):
    return re.sub(r"\s+", " ", (ROOT / rel).read_text())


class HeadlessRunnerKillSwitch(unittest.TestCase):
    def test_runner_design_says_it_has_not_moved(self):
        self.assertIn("still reads the previous switch ticket", flat("docs/design/headless-runner.md"))

    def test_inventory_says_the_runner_still_reads_the_previous_switch(self):
        text = flat("docs/skills-inventory.md")
        self.assertIn("still reads the previous kill switch", text)
        self.assertNotIn("design notes under `docs/design/` still name the old kill switch", text)


if __name__ == "__main__":
    unittest.main()
