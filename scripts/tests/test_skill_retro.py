"""The retro skill's counting script.
Run: python3 -m unittest scripts.tests.test_skill_retro -v"""
import contextlib
import importlib.util
import io
import json
import subprocess
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "retro" / "scripts" / "pr_figures.py"
_spec = importlib.util.spec_from_file_location("pr_figures", SCRIPT)
pr_figures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr_figures)

IMPORTANT = "| 🔴 Important | The limit is missing. `[ticket-mismatch / coder-hook]` prevent: DEMO-7 (new) | `a.py:3` | judgement |"
NIT = "| 🟡 Nit | The old name stays. [doc-drift / coder-hook] prevent: DEMO-8 (repeat 12) | `b.md:9` | judgement |"
FIXED = "| ✅ Fixed | The old name stays. `[doc-drift]` prevent: DEMO-8 | `b.md:9` | judgement |"
NO_CLASS = "| 🟡 Nit | The `[text](url)` link is dead. | `c.md:1` | judgement |"


def pr(number, reviews=(), labels=(), merged="2026-01-05T10:00:00Z"):
    return {
        "url": f"https://example.org/pull/{number}", "createdAt": "2026-01-05T00:00:00Z", "mergedAt": merged,
        "reviews": {"nodes": [{"state": s, "submittedAt": at, "body": body} for s, at, body in reviews]},
        "timelineItems": {"nodes": [{"createdAt": at, "label": {"name": name}} for name, at in labels]},
    }


class Findings(unittest.TestCase):
    def read(self, body):
        return [row[:4] for row in pr_figures.findings(body)]

    def test_reads_severity_class_and_cause_with_or_without_backticks(self):
        self.assertEqual(self.read(f"{IMPORTANT}\n{NIT}"),
                         [("Important", "ticket-mismatch", "DEMO-7", True), ("Nit", "doc-drift", "DEMO-8", False)])

    def test_reads_every_severity_of_the_review_layout(self):
        layout = (SCRIPT.parents[3] / "roles" / "pr-review-layout.md").read_text(encoding="utf-8")
        counted = [r["severity"] for r in json.loads(layout.split("```json")[1].split("```")[0])["rows"] if r["counted"]]
        body = "\n".join(NIT.replace("🟡 Nit", f"x {severity}") for severity in counted)
        self.assertEqual([row[0] for row in pr_figures.findings(body)], counted)

    def test_leaves_out_fixed_rows_and_plain_text(self):
        self.assertEqual(self.read(f"{FIXED}\nAn Important `[doc-drift]` in a sentence."), [])

    def test_the_class_comes_from_the_finding_cell(self):
        row = "| 🟡 Nit | A `a \\| b` split. `[dead-code / none]` | `a.py:1` | x.md: [other / rule] |"
        self.assertEqual(self.read(row), [("Nit", "dead-code", None, False)])
        self.assertEqual(self.read("| 🟡 Nit | No class. | `a.py:1` | x.md: [other / rule] |"),
                         [("Nit", None, None, False)])


class Fetch(unittest.TestCase):
    def fetch(self, total_reviews):
        node = {"url": "https://example.org/pull/1", "reviews": {"totalCount": total_reviews, "nodes": [{}] * 100}}
        done = subprocess.CompletedProcess([], 0, stdout=json.dumps({"total": 1, "nodes": [node]}))
        with mock.patch.object(pr_figures.subprocess, "run", return_value=done), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            pr_figures.fetch("demo/repo", "2026-01-01")
        return err.getvalue()

    def test_warns_when_reviews_are_left_unread(self):
        self.assertIn("https://example.org/pull/1: read 100 of 101 reviews", self.fetch(101))

    def test_is_quiet_when_all_reviews_are_read(self):
        self.assertEqual(self.fetch(100), "")


class Figures(unittest.TestCase):
    def test_a_row_without_a_class_is_counted_once_per_pull_request(self):
        rounds = [("CHANGES_REQUESTED", "2026-01-05T01:00:00Z", NO_CLASS),
                  ("CHANGES_REQUESTED", "2026-01-05T02:00:00Z", NO_CLASS)]
        out = pr_figures.figures([pr(1, rounds), pr(2, rounds[:1])])
        self.assertEqual(out["findings_without_class"], 2)
        self.assertEqual(out["pull_requests_per_class"], {})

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
