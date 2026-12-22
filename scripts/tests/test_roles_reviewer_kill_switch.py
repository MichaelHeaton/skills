"""LAB-2975: one Iris timeout on the kill-switch read ended a reviewer run with no review."""

import pathlib
import unittest

PROMPT = (pathlib.Path(__file__).resolve().parents[2] / "profiles" / "routines" / "pr-reviewer.md").read_text()
STEP_1 = next(line for line in PROMPT.splitlines() if line.startswith("1. Kill switch:"))


class ReviewerKillSwitchTest(unittest.TestCase):
    def test_a_failed_read_is_tried_again(self):
        self.assertIn("up to three tries in all", STEP_1)

    def test_an_unreadable_switch_still_stops_the_run(self):
        self.assertIn("If all three error, stop: an unreadable switch counts as on.", STEP_1)
        self.assertIn("A ticket in the answer means paused: stop.", STEP_1)


if __name__ == "__main__":
    unittest.main()
