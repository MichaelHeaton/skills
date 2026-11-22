"""LAB-1352: when an agent fixes a review finding it also adds a test or check that would have caught it, and the reviewer
marks each finding checkable or judgement. Run: python3 -m unittest scripts.tests.test_roles_review_learning -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def role(name):
    return (ROOT / "roles" / name).read_text()


class FixerRule(unittest.TestCase):
    def test_fixer_requires_a_failing_test_or_a_stated_reason_per_finding(self):
        t = role("pr-fixer.md")
        self.assertRegex(t, r"(?is)fails on the old code and passes on the fix")
        self.assertRegex(t, r"(?is)judgement")
        self.assertRegex(t, r"(?is)naming the finding")

    def test_fixer_never_weakens_an_existing_check(self):
        t = role("pr-fixer.md")
        self.assertRegex(t, r"(?is)never weaken, skip, disable or\s+loosen an existing test or check")

    def test_fixer_replies_on_each_thread_as_the_app_and_never_resolves(self):
        t = re.sub(r"\s+", " ", role("pr-fixer.md"))
        self.assertIn("as the coding agents App and never as the owner", t)
        self.assertIn("name", t)
        self.assertIn("Never resolve a thread", t)

    def test_fixer_ends_its_ticket_comment_with_the_tally(self):
        t = re.sub(r"\s+", " ", role("pr-fixer.md"))
        self.assertIn("Findings fixed: N. Tests or checks added: N. Left as judgement: N. Deferred to a ticket: N.", t)

    def test_coder_points_at_the_same_rule(self):
        t = role("coder.md")
        self.assertIn("pr-fixer.md", t)
        self.assertRegex(t, r"(?is)review finding")


class ReviewerRule(unittest.TestCase):
    def test_reviewer_marks_every_finding_checkable_or_judgement(self):
        t = re.sub(r"\s+", " ", role("pr-reviewer.md"))
        self.assertIn("mark every finding `checkable`", t)
        self.assertIn("`judgement`", t)


if __name__ == "__main__":
    unittest.main()
