"""LAB-1461: the coder role's first Iris call is claim_lease; a refused claim means stop with no Iris writes.
The claim, lease and move to in progress happen together before\s+any\s+findings, and the role links the runbook.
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

    def test_claim_lease_is_first_iris_call_and_refusal_stops(self):
        self.assertRegex(self.text, r"(?is)first Iris call.{0,80}claim_lease|claim_lease.{0,80}first Iris call")
        self.assertRegex(self.text, r"(?is)refused.{0,200}stop.{0,200}no\s+(other\s+)?Iris\s+writes")
        self.assertRegex(self.text, r"(?is)no\s+fallback\s+connector")

    def test_claim_lease_and_in_progress_before_findings(self):
        self.assertRegex(self.text, r"(?is)in progress.{0,200}claim comment.{0,200}before\s+any\s+findings")

    def test_links_runbook(self):
        self.assertIn(RUNBOOK, self.text)

    def test_lease_step_precedes_reading_ticket_step(self):
        steps = re.findall(r"^(\d+)\. (.*)$", self.text, re.M)
        self.assertIn("claim_lease", steps[0][1])


if __name__ == "__main__":
    unittest.main()
