"""The coder role must tell the agent to wait for its Agent Author PR run to end and to start it again when it
failed or was cancelled. ci_start_request only says the run was started; a queued run keeps the patch it was started
with, so it can fail on a newer main.
Run: python3 -m unittest scripts.tests.test_roles_dispatch_confirm -v
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLES = ["coder.md"]


class RoleDispatchConfirm(unittest.TestCase):
    def test_roles_wait_for_the_run_and_start_again_on_failed_or_cancelled(self):
        for name in ROLES:
            text = (ROOT / "roles" / name).read_text()
            with self.subTest(role=name):
                self.assertRegex(text, r"(?is)ci_run_status.{0,80}succeeded or failed")
                self.assertRegex(text, r"(?is)cancelled.{0,160}start it once more")


if __name__ == "__main__":
    unittest.main()
