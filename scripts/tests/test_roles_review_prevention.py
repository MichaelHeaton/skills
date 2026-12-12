"""Every reviewer finding of a new kind gets one prevention ticket that names the check that would have caught
it; a repeat of a known kind gets a comment and a link on the existing ticket. Each test fails on the prompts as they
were before prevention tickets, which counted findings by class only and named no check.
Run: python3 -m unittest scripts.tests.test_roles_review_prevention -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def flat(rel):
    return re.sub(r"\s+", " ", (ROOT / rel).read_text())


def routine_prompt():
    text = (ROOT / "profiles" / "routines" / "pr-reviewer.md").read_text()
    return re.sub(r"\s+", " ", re.search(r"```text\n(.*?)\n```", text, re.S).group(1))


ROLE = flat("roles/pr-reviewer.md")
MANAGED = flat("profiles/managed-agents/agents/pr-reviewer.md")
ROUTINE = routine_prompt()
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
                self.assertIn("names the specific check that would have caught", text)
                for kind in ("a test", "a lint rule", "an AGENTS.md line", "a CI check"):
                    self.assertIn(kind, text)

    def test_repeat_gets_a_comment_and_a_link_not_a_new_ticket(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("<repo>#<pr> @ <sha>: <one line>", text)
                self.assertIn("one prevention ticket per cause and repo", text)

    def test_review_body_names_each_findings_prevention_ticket(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("prevent: <REF>", text)

    def test_lookup_error_is_never_read_as_not_found(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("Never read an error as \"not found\"", text)

    def test_routine_allows_only_class_and_prevention_tickets_beyond_comments(self):
        # Class tickets are allowed too: the role's Access section records the owner's decision.
        self.assertIn("create nothing but class, prevention and lint-rule tickets", ROUTINE)
        self.assertNotIn("Never use any other Iris write:", ROUTINE)
        self.assertIn("never change a ticket's status, labels, criteria, waits or any other field", ROUTINE)

    def test_routine_files_only_for_findings_new_in_this_round(self):
        # A finding kept open in step 4, or posted again after a description change (step 2), must not add another
        # comment and link to its prevention ticket each round, or repeat counts go up for the same finding.
        self.assertIn("give every finding new in this round (Nits included) one prevention ticket", ROUTINE)
        self.assertIn("A finding already posted in an earlier round, whether kept open in step 4 or posted again in a "
                      "step 2 description-change review, gets no new class, prevention or lint-rule comment or link", ROUTINE)
        self.assertIn("its row keeps the class, fix-at and `prevent: <REF>` it had", ROUTINE)

    def test_class_tickets_stay(self):
        # Chesterton's fence: the class count stays; prevention tickets sit under it.
        self.assertIn("Review finding class: <class> (<repo>)", ROLE)
        self.assertIn("relates link to its class ticket", ROLE)


if __name__ == "__main__":
    unittest.main()
