"""When an agent fixes a review finding it also adds a test or check that would have caught it, and the reviewer
marks each finding checkable or judgement. Run: python3 -m unittest scripts.tests.test_roles_review_learning -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def role(name):
    return (ROOT / "roles" / name).read_text()


class CoderRule(unittest.TestCase):
    def test_coder_requires_a_failing_test_or_a_stated_reason_per_finding(self):
        t = role("coder.md")
        self.assertRegex(t, r"(?is)fails on the old code and passes on the fix")
        self.assertRegex(t, r"(?is)judgement")
        self.assertRegex(t, r"(?is)naming the finding")

    def test_coder_never_weakens_an_existing_check(self):
        t = role("coder.md")
        self.assertRegex(t, r"(?is)never weaken, skip, disable or\s+loosen an existing test or check")

    def test_coder_stops_after_three_rounds_on_one_pull_request(self):
        t = re.sub(r"\s+", " ", role("coder.md"))
        self.assertIn("Stop after three rounds of fixes on one pull request", t)

    def test_coder_ends_its_ticket_comment_with_the_tally(self):
        t = re.sub(r"\s+", " ", role("coder.md"))
        self.assertIn("Findings fixed: N. Tests or checks added: N. Left as judgement: N. Deferred to a ticket: N.", t)

    def test_the_retired_fixer_role_is_gone(self):
        self.assertFalse((ROOT / "roles" / "pr-fixer.md").exists())


class CheckableMark(unittest.TestCase):
    def test_coder_reads_the_checkable_mark_from_the_source_column(self):
        t = re.sub(r"\s+", " ", role("coder.md"))
        self.assertIn("A finding whose Source in the review is not `judgement` is `checkable`", t)
        self.assertNotIn("the reviewer tagged `checkable`", t)

    def test_reviewer_and_layout_say_the_source_carries_the_mark(self):
        for name, said in (("pr-reviewer.md", "The review shows the mark in the finding's Source"),
                           ("pr-review-layout.md", "any other Source means `checkable`")):
            with self.subTest(name):
                self.assertIn(said, re.sub(r"\s+", " ", role(name)))


class ReviewerRule(unittest.TestCase):
    def test_reviewer_marks_every_finding_checkable_or_judgement(self):
        t = re.sub(r"\s+", " ", role("pr-reviewer.md"))
        self.assertIn("mark every finding `checkable`", t)
        self.assertIn("`judgement`", t)


if __name__ == "__main__":
    unittest.main()
