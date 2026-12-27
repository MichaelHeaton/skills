"""The coder and reviewer prompts say what to do when a ticket's space is closed to the agent.
Run: python3 -m unittest scripts.tests.test_roles_ticket_closed -v
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "profiles/routines/coder.md",
    "profiles/routines/pr-reviewer.md",
    "roles/coder.md",
    "roles/pr-reviewer.md",
)


def closed_rule(path):
    blocks = (" ".join(b.split()) for b in (ROOT / path).read_text().split("\n\n"))
    return " ".join(b for b in blocks if "A ticket closed to you" in b)


class TicketClosedToTheAgent(unittest.TestCase):
    def check(self, *needles):
        for path in FILES:
            for needle in needles:
                with self.subTest(path=path, needle=needle):
                    self.assertRegex(closed_rule(path), needle)

    def test_one_retry_then_a_failed_run_that_names_the_space(self):
        self.check(
            r"Make the same call once more",
            r"still refused.*end the run as failed",
            r"last message.*the ticket, its space.*the exact answer",
            r"Start no work",
        )

    def test_missing_access_is_kept_apart_from_an_outage(self):
        self.check(
            r"404 or 403.*space is closed to you",
            r"502 or 503 is the service being down, not missing access",
        )

    def test_the_rules_file_allows_the_one_retry(self):
        rules = " ".join((ROOT / "rules/coordinator-agent-rules.md").read_text().split())
        self.assertRegex(rules, r"do not retry a failed call.{0,200}one exception.{0,80}closed to (it|the agent)")


if __name__ == "__main__":
    unittest.main()
