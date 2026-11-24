"""LAB-1461: the coder role's first Iris call is claim_lease; a refused claim means stop with no Iris writes.
The lease and the move to in progress come before any findings, after the kill switch, scope and groomed checks,
and the role links the runbook.
Run: python3 -m unittest scripts.tests.test_roles_coder_lease -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = "https://github.com/MichaelHeaton/homelab-infra/blob/main/docs/runbooks/coder-start-identity.md"


class CoderLease(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "roles" / "coder.md").read_text()
        self.steps = {int(n): body for n, body in re.findall(r"^(\d+)\. (.*?)(?=^\d+\. |^## )", self.text, re.M | re.S)}

    def test_claim_lease_is_first_iris_call_and_refusal_stops(self):
        self.assertRegex(self.text, r"(?is)first Iris call.{0,80}claim_lease|claim_lease.{0,80}first Iris call")
        self.assertRegex(self.text, r"(?is)refused.{0,200}stop.{0,200}no\s+(other\s+)?Iris\s+writes")
        self.assertRegex(self.text, r"(?is)no\s+fallback\s+connector")

    def test_refused_claim_writes_no_closing_comment(self):
        self.assertRegex(self.text, r"(?is)refused .claim_lease.{0,200}no\s+closing\s+comment")

    def test_in_progress_move_before_any_findings(self):
        self.assertRegex(self.steps[3], r"(?is)move the ticket to in progress.{0,300}before any findings")

    def test_coordinator_writes_claim_comment(self):
        self.assertRegex(self.steps[3], r"(?is)coordinator writes the claim comment")

    def test_links_runbook(self):
        self.assertIn(RUNBOOK, self.text)

    def test_order_lease_then_stop_checks_then_in_progress(self):
        self.assertIn("claim_lease", self.steps[1])
        s2, s3 = self.steps[2], self.steps[3]
        for needle in ("kill switch", "scope", "groomed", "claim"):
            self.assertIn(needle, s2)
        self.assertNotIn("in progress", self.steps[1].split("claim_lease", 1)[0])
        self.assertIn("move the ticket to in progress", s3)
        self.assertLess(
            self.text.index("kill switch"), self.text.index("move the ticket to in progress"),
        )

    def test_access_lists_lease_and_in_progress(self):
        access = self.text.split("## Access", 1)[1]
        self.assertRegex(access, r"(?is)take a lease.{0,60}move it to in progress")


if __name__ == "__main__":
    unittest.main()
