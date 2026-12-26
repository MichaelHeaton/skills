"""The PR reviewer gives every finding a class and a fix-at, and counts it on one class ticket per class and
repo through the review-finding-classes report. Run: python3 -m unittest scripts.tests.test_roles_review_finding_classes -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLASSES = ROOT / "roles" / "review-finding-classes.md"
FIX_AT = ["linter", "coder-hook", "rule", "grooming", "none"]
START_IDS = ["lint-format", "missing-test", "doc-drift", "ticket-mismatch", "error-handling", "security",
             "naming-glossary", "dead-code", "wording-style", "comment-placement", "other"]


FILING = "roles/pr-reviewer-reference/finding-tickets.md"  # the one copy of the filing steps, for the role and the routine


def reviewer():
    text = (ROOT / "roles" / "pr-reviewer.md").read_text()
    assert "pr-reviewer-reference/finding-tickets.md" in text
    return re.sub(r"\s+", " ", text + (ROOT / FILING).read_text())


def class_ids():
    section = CLASSES.read_text().split("## Fix-at", 1)[0]
    return re.findall(r"^- `([a-z-]+)`: ", section, re.M)


class ClassList(unittest.TestCase):
    def test_class_list_has_the_starting_ids_once_each(self):
        ids = class_ids()
        self.assertEqual(sorted(ids), sorted(START_IDS))
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_class_line_has_a_description(self):
        for line in re.findall(r"^- `[a-z-]+`: .*$", CLASSES.read_text(), re.M):
            self.assertGreater(len(line.split(": ", 1)[1].strip()), 10, line)

    def test_class_list_defines_every_fix_at(self):
        t = CLASSES.read_text().split("## Fix-at", 1)[1]
        for f in FIX_AT:
            self.assertRegex(t, rf"(?m)^- `{f}`: ")


class ReviewerRole(unittest.TestCase):
    def test_role_names_the_class_list(self):
        self.assertIn("review-finding-classes.md", reviewer())

    def test_every_finding_gets_a_class_and_a_fix_at(self):
        t = reviewer()
        self.assertIn("every finding a class and a fix-at", t)
        for f in FIX_AT:
            self.assertIn(f"`{f}`", t)

    def test_class_and_fix_at_go_in_the_row(self):
        self.assertIn("both in the finding's row (for example `[missing-test / coder-hook]`)", reviewer())

    def test_files_through_the_named_report_never_an_ad_hoc_query(self):
        t = reviewer()
        self.assertIn("`review-finding-classes` report", t)
        self.assertIn("never an ad hoc query", t)

    def test_comments_are_checked_with_the_comment_check_skill(self):
        self.assertIn("skills/comment-check/SKILL.md", reviewer())
        routine = re.sub(r"\s+", " ", (ROOT / "profiles" / "routines" / "pr-reviewer.md").read_text())
        self.assertIn("skills/comment-check/SKILL.md", routine)
        self.assertTrue((ROOT / "skills" / "comment-check" / "SKILL.md").exists())

    def test_never_more_than_one_class_ticket_per_class_and_repo(self):
        t = reviewer()
        self.assertIn("Review finding class: <class> (<repo>)", t)
        self.assertIn("never more than one open ticket per class and repo", t)

    def test_new_class_ticket_has_the_agreed_labels_project_and_priority(self):
        t = reviewer()
        for s in ["`review-finding-class`", "`friction`", "`code-review`", "The project\" is the one the routine prompt names", "priority low"]:
            self.assertIn(s, t)

    def test_existing_ticket_gets_a_comment_and_a_relates_link(self):
        t = reviewer()
        self.assertIn("<repo>#<pr> @ <sha>: <one line>", t)
        self.assertIn("relates link to the pull request's ticket", t)

    def test_missing_report_or_access_files_nothing_and_reports_counts(self):
        t = reviewer()
        self.assertIn("If you cannot file, put the unfiled class counts in the ticket comment", t)
        self.assertIn("never read an error as \"not found\"", t)

    def test_access_section_allows_nine_iris_writes_on_class_prevention_and_lint_rule_tickets(self):
        # The class-ticket writes were widened to prevention and then lint-rule tickets; the paragraph states one rule.
        t = reviewer()
        self.assertIn("allows nine more Iris writes, on class, prevention and lint-rule tickets only", t)
        self.assertIn("create a class ticket", t)
        self.assertIn("comment on a class ticket", t)
        self.assertIn("add a relates link between the class ticket and the pull request's ticket", t)
        self.assertIn("create a prevention ticket", t)
        self.assertIn("comment on a prevention ticket", t)
        self.assertIn("add a relates link between a prevention ticket and its class ticket or the pull request's ticket", t)
        self.assertIn("allows the same nine writes and nothing more", t)
        for stale in ["exactly three more", "the same three and nothing more", "limit ticket creation to class tickets"]:
            self.assertNotIn(stale, t)
        for forbidden in ["No status moves", "edits to any other ticket", "no deletes", "create nothing but class, prevention and lint-rule tickets"]:
            self.assertIn(forbidden, t)
        self.assertIn("never pushes, approves, merges or requests changes", t)
        self.assertNotIn("They are not granted by this file", t)

    def test_managed_agents_prompt_allows_the_same_nine_writes_and_nothing_more(self):
        # The prompt wins over the role, so it states the same one rule: nine writes on class, prevention and lint-rule tickets.
        t = re.sub(r"\s+", " ", (ROOT / "profiles" / "managed-agents" / "agents" / "pr-reviewer.md").read_text())
        self.assertIn("In Iris you may write exactly nine things, on class, prevention and lint-rule tickets only", t)
        self.assertIn("create a class ticket", t)
        self.assertIn("comment on a class ticket", t)
        self.assertIn("add a relates link between the class ticket and the pull request's ticket", t)
        self.assertIn("create a prevention ticket", t)
        self.assertIn("comment on a prevention ticket", t)
        self.assertIn("add a relates link between a prevention ticket and its class ticket or the pull request's ticket", t)
        for stale in ["exactly three things", "widens the same three"]:
            self.assertNotIn(stale, t)
        for forbidden in ["no status moves", "no edits to any other ticket", "no deletes", "no tickets other than class tickets, prevention tickets and lint-rule tickets"]:
            self.assertIn(forbidden, t)
        self.assertIn("Never push, approve, merge, request changes or edit anything on GitHub", t)
        self.assertNotIn("You only comment. Never push, approve, merge, request changes or edit anything.", t)

    def test_prompt_runs_step_7_and_the_ticket_comment(self):
        t = re.sub(r"\s+", " ", (ROOT / "profiles" / "managed-agents" / "agents" / "pr-reviewer.md").read_text())
        self.assertIn("Follow step 7 of the role file for the class tickets, then write the one comment on the pull request's ticket", t)
        self.assertIn("6. Finish with one line", t)

    def test_none_findings_are_not_filed(self):
        self.assertIn("A finding with fix-at `none` gets no class ticket", reviewer())


if __name__ == "__main__":
    unittest.main()
