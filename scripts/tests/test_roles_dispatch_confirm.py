"""LAB-1365: roles that dispatch Agent Author PR must tell the agent to confirm the run and re-dispatch on cancelled.
A dispatch call only says 'accepted'; a newer dispatch can cancel a pending run before it starts.
Run: python3 -m unittest scripts.tests.test_roles_dispatch_confirm -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLES = ["coder.md", "pr-fixer.md"]


class RoleDispatchConfirm(unittest.TestCase):
    def test_roles_confirm_completed_success_and_redispatch_on_cancelled(self):
        for name in ROLES:
            text = (ROOT / "roles" / name).read_text()
            with self.subTest(role=name):
                self.assertRegex(text, r"(?is)completed.{0,40}success")
                self.assertRegex(text, r"(?is)cancelled.{0,120}re-?dispatch|re-?dispatch.{0,120}cancelled")


if __name__ == "__main__":
    unittest.main()
