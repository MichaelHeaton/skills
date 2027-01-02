"""The retro skill's counting script.
Run: python3 -m unittest scripts.tests.test_skill_retro -v"""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "retro" / "scripts" / "pr_figures.py"
_spec = importlib.util.spec_from_file_location("pr_figures", SCRIPT)
pr_figures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr_figures)

IMPORTANT = "| 🔴 Important | `a.py:3` | `[ticket-mismatch]` the limit is missing | prevent: DEMO-7 (new) |"
NIT = "| 🟡 Nit | `b.md:9` | `[doc-drift / stale]` the old name | prevent: DEMO-8 |"
FIXED = "| ✅ Fixed | `b.md:9` | `[doc-drift]` the old name | prevent: DEMO-8 |"


def pr(number, reviews=(), labels=(), merged="2026-01-05T10:00:00Z"):
    return {
        "url": f"https://example.org/pull/{number}", "createdAt": "2026-01-05T00:00:00Z", "mergedAt": merged,
        "reviews": {"nodes": [{"state": s, "submittedAt": at, "body": body} for s, at, body in reviews]},
        "timelineItems": {"nodes": [{"createdAt": at, "label": {"name": name}} for name, at in labels]},
    }


class Findings(unittest.TestCase):
    def test_reads_severity_class_and_cause(self):
        self.assertEqual(list(pr_figures.findings(f"{IMPORTANT}\n{NIT}")),
                         [("Important", "ticket-mismatch", "DEMO-7", True), ("Nit", "doc-drift", "DEMO-8", False)])

    def test_leaves_out_fixed_rows_and_plain_text(self):
        self.assertEqual(list(pr_figures.findings(f"{FIXED}\nAn Important `[doc-drift]` in a sentence.")), [])


class Figures(unittest.TestCase):
    def test_a_finding_repeated_across_rounds_counts_its_pull_request_once(self):
        rounds = [("CHANGES_REQUESTED", "2026-01-05T01:00:00Z", NIT), ("CHANGES_REQUESTED", "2026-01-05T02:00:00Z", NIT)]
        out = pr_figures.figures([pr(1, rounds), pr(2, rounds[:1])])
        self.assertEqual(out["pull_requests_per_class"], {"doc-drift": 2})
        self.assertEqual(out["causes_on_two_or_more"], {"DEMO-8": 2})
        self.assertEqual(out["sent_back"], {"once_or_more": 2, "twice_or_more": 1})

    def test_the_wait_for_a_person_runs_from_the_last_approval(self):
        approved = [("DISMISSED", "2026-01-05T01:00:00Z", ""), ("APPROVED", "2026-01-05T03:00:00Z", "")]
        out = pr_figures.figures([pr(1, approved, [("risk-accepted", "2026-01-05T08:00:00Z")])])
        self.assertEqual(out["waits"]["last_approval_to_person"], {"median_hours": 5.0, "over_4h": 1, "total_hours": 5})

    def test_an_ok_given_before_the_approval_is_no_wait(self):
        out = pr_figures.figures([pr(1, [("APPROVED", "2026-01-05T03:00:00Z", "")], [("risk-accepted", "2026-01-05T01:00:00Z")])])
        self.assertNotIn("last_approval_to_person", out["waits"])

    def test_no_pull_requests(self):
        self.assertEqual(pr_figures.figures([])["merged"], 0)


if __name__ == "__main__":
    unittest.main()
