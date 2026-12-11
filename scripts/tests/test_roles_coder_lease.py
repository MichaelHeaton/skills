"""LAB-1461: the coder role's first Iris call is claim_lease. SKILLS-77 (Michael's decision, 11 Dec 2026): a refused
claim writes one short comment saying so, then stops with no other Iris writes.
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
        self.assertRegex(self.text, r"(?is)refused.{0,200}one short comment.{0,300}no\s+other\s+Iris\s+writes")
        self.assertRegex(self.text, r"(?is)no\s+fallback\s+connector")

    def test_refused_claim_writes_one_comment(self):
        stops = self.text.split("## Stops", 1)[1]
        self.assertRegex(stops, r"(?is)refused\s+.claim_lease.{0,40}writes one short comment")
        self.assertRegex(stops, r"(?is)one comment per refused run")
        self.assertNotIn("writes nothing to Iris", self.text)

    def test_refused_claim_names_the_routine_that_still_stops_silently(self):
        stops = self.text.split("## Stops", 1)[1]
        self.assertRegex(stops, r"(?is)profiles/routines/coder\.md.{0,200}still.{0,200}SKILLS-249")

    def test_in_progress_move_before_any_findings(self):
        self.assertRegex(self.steps[3], r"(?is)move the ticket to in progress.{0,300}before any findings")

    def test_coder_writes_its_own_claim_comment(self):
        # SKILLS-72: the dispatcher writes no claim comment, so the coder writes it once it holds the lease.
        self.assertRegex(self.steps[3], r"(?is)write the claim comment \(rule 12\)")
        self.assertIn("instructions: skills@<sha>", self.steps[3])
        self.assertNotRegex(self.text, r"(?is)coordinator writes the claim comment")

    def test_runbook_rule_2_taken_with_claim_comment(self):
        self.assertRegex(self.steps[1], r"(?is)rule 1.{0,200}lease and status move.{0,200}claim comment is yours")
        self.assertNotRegex(self.steps[1], r"(?is)claim comment stays with\s+the\s+coordinator")

    def test_step_2_points_to_stops_without_restating_them(self):
        self.assertRegex(self.steps[2], r"(?is)every stop from here on follows Stops")
        self.assertNotIn("end_lease", self.steps[2])
        self.assertNotIn("rule 12", self.steps[2])

    def test_stops_section_covers_refused_claim_and_end_lease(self):
        stops = self.text.split("## Stops", 1)[1]
        self.assertRegex(stops, r"(?is)claim_lease.{0,20}is refused")
        self.assertRegex(stops, r"(?is)end_lease")
        self.assertRegex(stops, r"(?is)refused.{0,40}writes one short comment")
        self.assertNotRegex(stops, r"(?i)always leaves the ticket with a comment")

    def test_wait_stops_end_lease(self):
        for n in (7, 9):
            self.assertRegex(self.steps[n], r"(?is)end(ing)? the lease")

    def test_handoff_ends_lease(self):
        self.assertRegex(self.steps[10], r"(?is)end_lease")

    def test_lines_wrapped(self):
        body = self.text.split("---", 2)[2]
        for n, line in enumerate(body.splitlines(), 1):
            if line.startswith("[") and "]: http" in line:
                continue
            self.assertLessEqual(len(line), 118, f"roles/coder.md body line {n} is {len(line)} characters")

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
        self.assertRegex(access, r"(?is)take a lease.{0,60}move\s+it\s+to in progress")


if __name__ == "__main__":
    unittest.main()
