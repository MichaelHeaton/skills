"""A review whose only open findings are Nits approves, and the coder fixes them in the same pull request.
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
CODER_ROUTINE = routine("coder")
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

    def test_every_reviewer_prompt_lists_the_nits_for_the_coder(self):
        # PR Review Sweep keeps the approval only for a push to files a Nit row's Where cell names in backticks.
        for name, text in REVIEWERS.items():
            with self.subTest(name):
                self.assertIn("name in its Where cell, in backticks, every file its fix may touch", text)


class Coder(unittest.TestCase):
    def test_a_nit_only_approval_is_work_not_nothing_to_do(self):
        self.assertIn("Nits on an approval", CODER_ROUTINE)
        work = section("Is there work")
        self.assertIn('This is work, never "nothing to do"', work)
        self.assertLess(work.index("Nits on an approval"), work.index("If none holds and the pull request is the payload"))

    def test_the_nit_fix_does_not_merge_main_first(self):
        self.assertIn("When only Nits are open, the next section decides that instead", section("Before you fix anything"))
        nits = section("Only Nits are open")
        self.assertIn("**Do not merge main in** unless", nits)
        self.assertIn("**Pass `--behind-ok`**", nits)

    def test_the_merge_does_not_wait_and_a_refused_push_is_not_sent_again(self):
        nits = section("Only Nits are open")
        self.assertIn("Answer a Nit whose fix needs another file `Not changed: <reason>`", nits)
        for text in (nits, CODER_ROLE):
            self.assertIn("The merge does not wait".lower(), text.lower())
            self.assertRegex(text, "stop and do not send it again")
        for text in (CODER_ROLE, *REVIEWERS.values(), flat(LAYOUT), flat(read("profiles/routines/coder.md"))):
            self.assertNotRegex(text, "limited time|time limit")

    def test_role_fixes_nits_in_place_and_counts_no_round(self):
        self.assertIn("fix the Nits in the same pull request", CODER_ROLE)
        self.assertIn("Only a `changes needed` review counts as a round", CODER_ROLE)


if __name__ == "__main__":
    unittest.main()
