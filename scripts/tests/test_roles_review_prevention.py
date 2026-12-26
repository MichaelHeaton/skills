"""Every reviewer finding of a new kind gets one prevention ticket that names the check that would have caught
it; a repeat of a known kind gets a comment and a link on the existing ticket. Each test fails on the prompts as they
were before prevention tickets, which counted findings by class only and named no check.
Run: python3 -m unittest scripts.tests.test_roles_review_prevention -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def flat(rel):
    return re.sub(r"\s+", " ", (ROOT / rel).read_text())


def routine_prompt():
    text = (ROOT / "profiles" / "routines" / "pr-reviewer.md").read_text()
    return re.sub(r"\s+", " ", re.search(r"```text\n(.*?)\n```", text, re.S).group(1))


FILING = "roles/pr-reviewer-reference/finding-tickets.md"  # the one copy of the filing steps, for the role and the routine
ROLE = flat("roles/pr-reviewer.md") + " " + flat(FILING)
MANAGED = flat("profiles/managed-agents/agents/pr-reviewer.md")
PROMPT = routine_prompt()
ROUTINE = PROMPT + " " + flat(FILING)
ALL = {"role": ROLE, "managed": MANAGED, "routine": ROUTINE}
TITLE = "Prevent (<repo>): <cause>"


class PreventionTicket(unittest.TestCase):
    def test_every_prompt_files_a_prevention_ticket_per_new_kind(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("prevention ticket", text)
                self.assertIn(TITLE, text)
                self.assertIn("Nits included", text)

    def test_ticket_names_the_specific_check(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertRegex(text, "names the specific check that would have caught")
                for kind in ("a test", "a lint rule", "an AGENTS.md line", "a CI check"):
                    self.assertIn(kind, text)

    def test_repeat_gets_a_comment_and_a_link_not_a_new_ticket(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("<repo>#<pr> @ <sha>: <path:line> <one line>", text)
                self.assertIn("one prevention ticket per cause and repo", text)

    def test_review_body_names_each_findings_prevention_ticket(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("prevent: <REF>", text)

    def test_lookup_error_is_never_read_as_not_found(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("never read an error as \"not found\"", text.lower())

    def test_routine_allows_only_class_and_prevention_tickets_beyond_comments(self):
        # Class tickets are allowed too: the role's Access section records the owner's decision.
        self.assertIn("create nothing but class, prevention and lint-rule tickets", PROMPT)
        self.assertNotIn("Never use any other Iris write:", ROUTINE)
        self.assertIn("Never change a ticket's status, labels, criteria, waits or any other field", PROMPT)

    def test_routine_files_only_for_findings_new_in_this_round(self):
        # A finding kept open in step 4, or posted again after a description change (step 2), must not add another
        # comment and link to its prevention ticket each round, or repeat counts go up for the same finding.
        self.assertIn("when a finding is new in this round (Nits included), follow roles/pr-reviewer-reference/finding-tickets.md before you post", PROMPT)
        self.assertIn("A finding already posted in an earlier round, whether kept open here or posted again after a "
                      "description change, gets no new class, prevention or lint-rule comment or link", PROMPT)
        self.assertIn("its row keeps the class, fix-at and `prevent: <REF>` it had", PROMPT)

    def test_class_tickets_stay(self):
        # Chesterton's fence: the class count stays; prevention tickets sit under it.
        self.assertIn("Review finding class: <class> (<repo>)", ROLE)
        self.assertIn("relates link to its class ticket", ROLE)


class OnePerCause(unittest.TestCase):
    def test_search_then_link_path(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("same class and the same check would catch both", text)
                self.assertIn("Search before filing", text)
        self.assertIn("A known cause gets no new ticket", ROUTINE)
        self.assertIn("instead of a new ticket", MANAGED)

    def test_merged_into_ticket_is_reachable(self):
        self.assertIn("closed prevention links and follow each one's `duplicate_of` to an open ticket", ROUTINE)
        self.assertIn("closed prevention links and", " ".join(ROLE.split()))
        self.assertIn("`duplicate_of`", MANAGED)

    def test_code_check_is_filed_as_a_code_ticket(self):
        filing = flat(FILING)
        self.assertIn("type `code`, with origin the pull request's ticket (Iris refuses a code ticket without an origin) "
                      "and criteria each with a verify line", filing)
        self.assertIn("**when its check is a rule or wording only** (an AGENTS.md, REVIEW.md or role-file line): type "
                      "`task`", filing)
        for name, text in (("role", ROLE), ("managed", MANAGED)):
            with self.subTest(name):
                self.assertIn("type `code` with origin the pull request's ticket and criteria with verify lines when "
                              "its check is code, otherwise type `task`", text)

    def test_rows_and_comment_carry_the_repeat_count(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("prevent: <REF> (new)", text)
                self.assertIn("prevent: <REF> (repeat <N>)", text)
        self.assertIn("prevention <each ref filed or linked with (new) or (repeat <N>) as on its row", ROUTINE)
        self.assertIn("with `(new)` or `(repeat <N>)` as on its finding row", ROLE)
        self.assertIn("pr-review-layout.md#prevention-line", ROLE)

    def test_layout_rows_with_the_suffix_still_count(self):
        layout = (ROOT / "roles" / "pr-review-layout.md").read_text()
        section = layout.split("## Prevention line")[1].split("\n## ")[0]
        block = re.search(r"```json\n(.*?)\n```", layout, re.S).group(1)
        regexes = [re.compile(row["regex"]) for row in json.loads(block)["rows"]]
        rows = [line for line in section.splitlines() if line.startswith("| ")]
        self.assertEqual(len(rows), 2)
        for row in rows:
            with self.subTest(row):
                self.assertRegex(row, r"prevent: [A-Z]+-\d+ \((new|repeat \d+)\)")
                self.assertTrue(any(rx.search(row) for rx in regexes))

    def test_reason_is_recorded_next_to_the_prompt(self):
        header = flat("profiles/routines/pr-reviewer.md").split("## Prompt")[0]
        self.assertIn("docs/decisions/pr-reviewer-routine.md", header)
        self.assertIn("The coder takes only code and bug tickets", flat("docs/decisions/pr-reviewer-routine.md"))


if __name__ == "__main__":
    unittest.main()
