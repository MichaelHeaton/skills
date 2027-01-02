"""The reviewer re-reviews an already-reviewed head when the PR description changed after a changes-needed
verdict, and still stops for the same description, a review with no hash line, or an approval. The rule mirrors
`review_again_refusal` in homelab-infra scripts/agent_author_pr.py; the model below is a copy of it so the
worked cases in roles/pr-reviewer.md stay right.
Run: python3 -m unittest scripts.tests.test_roles_review_again -v
"""
import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLE = " ".join((ROOT / "roles" / "pr-reviewer.md").read_text().split())
MANAGED = " ".join((ROOT / "profiles" / "managed-agents" / "agents" / "pr-reviewer.md").read_text().split())
ROUTINE = " ".join((ROOT / "profiles" / "routines" / "pr-reviewer.md").read_text().split())
CODER = (ROOT / "roles" / "coder-reference" / "open-pull-request.md").read_text()
BOT = "michaelheaton-pr-reviewer[bot]"
MARK = re.compile(r"<!-- pr-description-sha256: ([0-9a-f]{16}) -->")
READ = re.compile(r"<!-- pr-reviewed-commit: ([0-9a-f]{40}) -->")


def description_hash(text):
    return hashlib.sha256((text or "").replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()[:16]


def reviewed_commit(r):
    return (READ.findall(r["body"]) or [r["commit_id"]])[-1]


def stops(reviews, head, desc):
    """True when the role says stop (already reviewed), as review_again_refusal refuses."""
    mine = [r for r in reviews if r["user"] == BOT and reviewed_commit(r) == head]
    if not mine:
        return False
    marks = [(MARK.findall(r["body"]) or [None])[-1] for r in mine]
    if any(m in (None, description_hash(desc)) for m in marks):
        return True
    return mine[-1]["state"] == "APPROVED"


def review(body, desc=None, state="COMMENTED", head="a" * 40, user=BOT, read=None):
    if read is not None:
        body += "\n<!-- pr-reviewed-commit: %s -->" % read
    if desc is not None:
        body += "\n<!-- pr-description-sha256: %s -->" % description_hash(desc)
    return {"user": user, "commit_id": head, "body": body, "state": state}


class ReviewAgainRule(unittest.TestCase):
    head = "a" * 40

    def test_role_states_the_rule(self):
        self.assertIn("## Re-review at the same head", (ROOT / "roles" / "pr-reviewer.md").read_text())
        for phrase in ("<!-- pr-description-sha256: <16 hex> -->",
                       "carries the current description's hash, or carries no hash line",
                       "The latest of them has the state `APPROVED`: stop",
                       "review again, once",
                       "first 16 hex characters of sha256 over the description with CRLF turned into LF and outer blank space stripped",
                       "`review_again_refusal`"):
            self.assertIn(phrase, ROLE)

    def test_step_2_and_stops_use_the_rule(self):
        self.assertNotIn("If you already reviewed the current head commit, stop", ROLE)
        self.assertNotIn("when the head commit is already reviewed", ROLE)
        self.assertIn("apply the [re-review rule](#re-review-at-the-same-head)", ROLE)
        stops_section = ROLE.split("## Stops", 1)[1]
        self.assertIn("re-review rule", stops_section)
        for case in ("current description's hash", "no hash line", "an approval"):
            self.assertIn(case, stops_section)

    def test_purpose_points_at_the_rule(self):
        purpose = ROLE.split("## Purpose", 1)[1].split("## Prompt", 1)[0]
        self.assertNotIn("that has not been reviewed at its current head,", purpose)
        self.assertIn("not yet reviewed at its current head and description", purpose)
        self.assertIn("(#re-review-at-the-same-head)", purpose)

    def test_managed_prompt_matches(self):
        self.assertNotIn("Drop any that already has a review by `michaelheaton-pr-reviewer[bot]` whose `commit_id` equals", MANAGED)
        self.assertIn("pr-description-sha256", MANAGED)
        self.assertIn("carries no such line, or the latest has the state `APPROVED`", MANAGED)

    def test_no_review_at_head_reviews(self):
        self.assertFalse(stops([review("Verdict: changes needed", "old", head="b" * 40)], self.head, "new"))

    def test_description_changed_after_changes_needed_reviews_again(self):
        self.assertFalse(stops([review("Verdict: changes needed", "old")], self.head, "new"))

    def test_same_description_stops(self):
        self.assertTrue(stops([review("Verdict: changes needed", "same")], self.head, "same"))
        self.assertTrue(stops([review("x", "same")], self.head, "  same\r\n"))  # CRLF and outer space even out

    def test_review_without_hash_line_stops(self):
        self.assertTrue(stops([review("Verdict: changes needed")], self.head, "new"))

    def test_latest_approved_stops(self):
        self.assertTrue(stops([review("x", "old", state="APPROVED")], self.head, "new"))

    def test_only_one_more_review_per_description(self):
        reviews = [review("Verdict: changes needed", "v1"), review("Verdict: changes needed", "v2")]
        self.assertTrue(stops(reviews, self.head, "v2"))
        self.assertFalse(stops(reviews, self.head, "v3"))

    def test_last_hash_line_counts(self):
        body = "quoted <!-- pr-description-sha256: %s -->" % description_hash("new")
        self.assertFalse(stops([review(body, "old")], self.head, "new"))

    def test_approval_moved_onto_the_head_reviews(self):
        self.assertFalse(stops([review("x", "same", state="APPROVED", read="b" * 40)], self.head, "same"))

    def test_marker_at_the_head_stops(self):
        self.assertTrue(stops([review("x", "same", read=self.head)], self.head, "same"))

    def test_last_commit_marker_counts(self):
        body = "quoted <!-- pr-reviewed-commit: %s -->" % self.head
        self.assertFalse(stops([review(body, "same", read="b" * 40)], self.head, "same"))

    def test_every_prompt_reads_the_marker_before_commit_id(self):
        for text in (ROLE, ROUTINE, MANAGED):
            self.assertIn("`<!-- pr-reviewed-commit: <40 hex> -->` line", text)
            self.assertIn("only when it has no such line", text)
            self.assertNotIn("`commit_id` equals the head sha", text)
            self.assertNotIn("commit_id equals head.sha", text)
        self.assertIn('scan("<!-- pr-reviewed-commit: ([0-9a-f]{40}) -->")', CODER)

    def test_other_authors_ignored(self):
        self.assertFalse(stops([review("x", "new", user="someone")], self.head, "new"))

    def test_hash_matches_homelab_helper(self):
        # description_hash("") in homelab-infra: sha256 of the empty string, first 16 hex.
        self.assertEqual(description_hash(None), "e3b0c44298fc1c14")


if __name__ == "__main__":
    unittest.main()
