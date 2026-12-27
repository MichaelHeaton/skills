"""When an agent fixes a review finding it also adds a test or check that would have caught it, and the reviewer
marks each finding checkable or judgement. Run: python3 -m unittest scripts.tests.test_roles_review_learning -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def role(name):
    return (ROOT / "roles" / name).read_text()


def fixing():
    """What a live run reads when it fixes findings. The role alone held these rules once, and no live run reads it."""
    return re.sub(r"\s+", " ", role("coder-reference/open-pull-request.md"))


class CoderRule(unittest.TestCase):
    def test_the_prompt_sends_a_run_on_a_pull_request_to_the_file(self):
        self.assertIn("- A pull request: read open-pull-request.md.",
                      (ROOT / "profiles" / "routines" / "coder.md").read_text())

    def test_the_test_comes_before_the_change(self):
        prompt = (ROOT / "profiles" / "routines" / "coder.md").read_text()
        self.assertIn("see it fail before you write the change", prompt)
        self.assertIn("read tdd.md", prompt)

    def test_each_fix_comes_with_a_check_that_failed_first_or_a_reason(self):
        self.assertIn("**Each fix comes with a check**", fixing())
        self.assertIn("Run it on the old code, where it must fail, then on the fix", fixing())
        self.assertIn("When no check fits (judgement, design, wording), say why on the thread", fixing())

    def test_a_check_is_never_weakened_to_clear_a_finding(self):
        self.assertIn("Never weaken, skip or disable a test or check to clear a finding", fixing())

    def test_three_rounds_then_a_question(self):
        self.assertIn("When the latest review says `Verdict: changes needed`, count the earlier ones", fixing())
        self.assertIn("At three, push no more fixes: stop under the stopping rule and ask Michael", fixing())
        self.assertIn("A push after an approval does not count", fixing())

    def test_a_finding_left_for_later_has_a_ticket(self):
        self.assertIn("A finding left for later goes to a linked ticket, named on its thread", fixing())

    def test_the_comment_ends_with_the_tally(self):
        self.assertIn("Findings fixed: N. Tests or checks added: N. Left as judgement: N. Deferred to a ticket: N.",
                      fixing())

    def test_the_role_leaves_them_to_that_file(self):
        self.assertNotIn("Findings fixed: N.", role("coder.md"))

    def test_the_retired_fixer_role_is_gone(self):
        self.assertFalse((ROOT / "roles" / "pr-fixer.md").exists())


class CheckableMark(unittest.TestCase):
    def test_coder_reads_the_checkable_mark_from_the_source_column(self):
        t = fixing()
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
