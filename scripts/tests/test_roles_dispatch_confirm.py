"""The coder prompt must tell the agent to wait for its Agent Author PR run to end and to start it again when it
failed. ci_start_request only says the run was started; a queued run keeps the patch it was started
with, so it can fail on a newer main.
Run: python3 -m unittest scripts.tests.test_roles_dispatch_confirm -v
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class RoleDispatchConfirm(unittest.TestCase):
    def test_roles_wait_for_the_run_and_start_again_on_failed_or_cancelled(self):
        prompt = (ROOT / "profiles/routines/coder.md").read_text()
        self.assertRegex(prompt, r"(?is)ci_run_status.{0,120}succeeded or failed")
        self.assertIn("On failure read ci_error_log, fix once", prompt)
        role = " ".join((ROOT / "roles/coder.md").read_text().split())
        self.assertIn("cancelled counts as failed: start it once more, one run at a time", role)


if __name__ == "__main__":
    unittest.main()
