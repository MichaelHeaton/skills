"""The coder re-reads its ticket before every push and passes the saved read to the pre-push gate (SKILLS-335).
Run: python3 -m unittest scripts.tests.test_roles_coder_reread -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class CoderReread(unittest.TestCase):
    def test_role_and_routine_reread_and_pass_ticket_to_gate(self):
        for path in ("roles/coder.md", "profiles/routines/coder.md"):
            text = (ROOT / path).read_text()
            self.assertRegex(text, r"(?is)re-read the ticket.{0,80}get_ticket", path)
            self.assertRegex(text, r"(?is)hold.{0,40}block.{0,80}(unanswered|nothing has answered)", path)
            self.assertIn("--ticket ticket.json --run-id <session id>", text, path)
            self.assertRegex(text, r"(?is)Criterion N.{0,120}fenced", path)
            self.assertRegex(text, r"(?is)follow-up.{0,80}no ticket ref", path)
            self.assertRegex(text, r"(?is)docs/design/.{0,120}sign-off", path)


if __name__ == "__main__":
    unittest.main()
