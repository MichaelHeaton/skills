"""A review whose only open findings are Nits approves and is not work for the coder.
Run: python3 -m unittest scripts.tests.test_roles_nit_only_approval -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text):
    return re.sub(r"\s+", " ", text)


def routine(name):
    return re.search(r"```text\n(.*?)\n```", read(f"profiles/routines/{name}.md"), re.S).group(1)


LAYOUT = read("roles/pr-review-layout.md")
REVIEWERS = {
    "role": flat(read("roles/pr-reviewer.md")),
    "managed": flat(read("profiles/managed-agents/agents/pr-reviewer.md")),
    "routine": flat(routine("pr-reviewer")),
}
CODER_ROLE = flat(read("roles/coder.md"))
OPEN_PR = read("roles/coder-reference/open-pull-request.md")


def section(heading):
    return flat(re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", OPEN_PR, re.S | re.M).group(1))


class Layout(unittest.TestCase):
    def test_only_nit_and_fixed_rows_allow_ready_to_merge(self):
        rows = json.loads(re.search(r"^```json\n(.*?)\n```$", LAYOUT, re.S | re.M).group(1))["rows"]
        allows = {r["severity"]: r["allows"] for r in rows}
        self.assertEqual(allows, {"Important": "changes needed", "Practice": "changes needed",
                                  "Nit": "ready to merge", "Pre-existing": "changes needed", "Fixed": "ready to merge"})

    def test_checks_mergeability_and_criteria_still_block(self):
        self.assertIn("A failing, pending or missing required check, a conflict and an unmet criterion are never a Nit",
                      flat(LAYOUT))
        for name, text in REVIEWERS.items():
            with self.subTest(name):
                self.assertIn("A failing, pending or missing required check, a conflict and an unmet criterion are "
                              "tagged Important, never Nit", text)


class Reviewers(unittest.TestCase):
    def test_every_reviewer_prompt_approves_a_nit_only_review(self):
        for name, text in REVIEWERS.items():
            with self.subTest(name):
                self.assertIn("A review whose only open findings are Nits is `Verdict: ready to merge`", text)
                self.assertNotIn("Nits included, every", text)
                self.assertNotIn("no open findings at all", text)

    def test_every_reviewer_prompt_names_each_nits_files(self):
        for name, text in REVIEWERS.items():
            with self.subTest(name):
                self.assertIn("name in its Where cell, in backticks, every file its fix may touch", text)


class Coder(unittest.TestCase):
    TEXTS = {"role": CODER_ROLE, "routine": flat(routine("coder")), "open PR": flat(OPEN_PR)}

    def test_a_nit_only_approval_is_not_work_and_nothing_is_pushed(self):
        for name, text in self.TEXTS.items():
            with self.subTest(name):
                self.assertIn("An approved pull request with only Nits open is not work: push nothing and stop", text)
                self.assertNotRegex(text, "Nits on an approval|fix the Nits in the same pull request|Nits at once")
        self.assertNotIn("Nits on an approval", section("Is there work").split("An approved pull request")[0])

<<<<<<< HEAD
    def test_a_push_for_another_reason_still_fixes_the_nits(self):
        for name, text in self.TEXTS.items():
            with self.subTest(name):
                self.assertIn("When you push for another reason (a changes-needed review, a failed check or a "
                              "conflict), fix the open Nits in that same push", text)

    def test_what_must_be_fixed_before_the_merge_is_important(self):
        for name, text in {**self.TEXTS, **REVIEWERS, "layout": flat(LAYOUT)}.items():
            with self.subTest(name):
                self.assertIn("The reviewer marks anything that must be fixed before the merge as Important", text)

    def test_a_refused_push_is_not_sent_again(self):
        for name in ("role", "open PR"):
            with self.subTest(name):
                self.assertIn("stop and do not send it again", self.TEXTS[name])

    def test_no_prompt_gives_the_coder_a_time_limit(self):
        for text in (*self.TEXTS.values(), *REVIEWERS.values(), flat(LAYOUT), flat(read("profiles/routines/coder.md"))):
            self.assertNotRegex(text, "limited time|time limit")

    def test_only_a_changes_needed_review_counts_as_a_round(self):
=======
    def test_the_merge_does_not_wait_and_a_refused_push_is_not_sent_again(self):
        nits = section("Only Nits are open")
        self.assertIn("Answer a Nit whose fix needs another file `Not changed: <reason>`", nits)
        self.assertIn("The merge does not wait", nits)
        self.assertRegex(nits, "stop and do not\\s+send it again")
        for text in (CODER_ROLE, *REVIEWERS.values(), flat(LAYOUT), flat(read("profiles/routines/coder.md"))):
            self.assertNotRegex(text, "limited time|time limit")

    def test_nits_are_fixed_in_place_and_count_no_round(self):
        self.assertIn("in one push on the approved head", section("Only Nits are open"))
>>>>>>> f732faa (refactor(coder): the role points to the coder prompt and lists only what differs (SKILLS-535))
        self.assertIn("Only a `changes needed` review counts as a round", CODER_ROLE)


if __name__ == "__main__":
    unittest.main()
