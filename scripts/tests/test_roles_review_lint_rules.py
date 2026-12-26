"""A repeated finding a pre-commit hook could catch becomes one shared `Lint rule:` ticket in the skills space, and a
finding a shared hook already catches names that hook instead. Each test fails on the prompts as they were before,
which filed only per-repository prevention tickets and never read the shared hooks.
Run: python3 -m unittest scripts.tests.test_roles_review_lint_rules -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def flat(rel):
    return re.sub(r"\s+", " ", (ROOT / rel).read_text())


def routine_prompt():
    text = (ROOT / "profiles" / "routines" / "pr-reviewer.md").read_text()
    return re.sub(r"\s+", " ", re.search(r"```text\n(.*?)\n```", text, re.S).group(1))


FILING = "roles/pr-reviewer-reference/finding-tickets.md"  # the one copy of the filing steps, for the role and the routine
ROLE = flat("roles/pr-reviewer.md") + " " + flat(FILING)
MANAGED = flat("profiles/managed-agents/agents/pr-reviewer.md")
PROMPT = routine_prompt()
ROUTINE = PROMPT + " " + flat(FILING)
ALL = {"role": ROLE, "managed": MANAGED, "routine": ROUTINE}


class LintRuleTickets(unittest.TestCase):
    def test_every_prompt_uses_the_same_title_and_label(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("Lint rule: <cause>", text)
                self.assertIn("`lint-rule`", text)

    def test_only_linter_and_hook_catchable_coder_hook_findings(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("whose fix-at is `linter`", text)
                self.assertIn("`coder-hook` finding a pre-commit hook could catch", text)

    def test_shared_hook_already_covering_names_the_hook_and_files_no_rule(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn(".pre-commit-hooks.yaml", text)
                self.assertIn("hook: <hook id>", text)
                self.assertIn("repo not on shared lint: <hook id>", text)
                self.assertIn(".pre-commit-config.yaml", text)

    def test_only_a_repeat_gets_a_rule_ticket(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("already carries an earlier", text)
                self.assertIn("an open prevention ticket for the same check exists for another repository", text)

    def test_dedupe_searches_first_and_never_reads_an_error_as_not_found(self):
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("search open skills tickets labeled `lint-rule` whose title starts `lint rule:`", text.lower())
                self.assertIn("<repo>#<pr> @ <sha>: <path:line>", text)
                self.assertIn("not found", text)
                self.assertIn("unfiled rule", text)

    def test_new_rule_ticket_fields(self):
        for name, text in (("role", ROLE), ("routine", ROUTINE)):
            with self.subTest(name):
                for part in ("labels `lint-rule`, `code-review` and `friction`", "product skills", "priority low",
                             "proposed hook", "false-positive risks"):
                    self.assertIn(part, text)

    def test_new_rule_ticket_names_its_origin(self):
        # Iris refuses a type code ticket that does not say which ticket it came from.
        for name, text in ALL.items():
            with self.subTest(name):
                self.assertIn("origin the pull request's ticket", text)
                self.assertIn("If the create is refused, file nothing more for that rule and list the unfiled rule",
                              text)
        self.assertGreaterEqual(ROLE.count("origin the pull request's ticket"), 2, "step 7 and the Access entry")

    def test_repo_specific_checks_stay_per_repo(self):
        self.assertIn("**Only this repository can run the check**", flat(FILING))
        self.assertIn("the prevention ticket is enough, for a repo-local hook", flat(FILING))
        self.assertIn("a check only one repository can run, keeps only its prevention ticket", MANAGED)

    def test_reviewer_never_grooms_or_closes_rule_tickets(self):
        self.assertIn("Never groom, fix, approve for the coder, change the priority of or close any of them", flat(FILING))

    def test_api_runner_lists_the_rule_instead_of_filing(self):
        self.assertIn("It has no report tool and no ticket create", PROMPT)
        self.assertIn("file no class, prevention or lint-rule ticket, and list the unfiled class counts, causes with "
                      "their checks, and lint rules (cause and proposed hook) in the step 6 comment", PROMPT)

    def test_access_lists_the_lint_rule_writes_and_nothing_else(self):
        self.assertIn("create a lint-rule ticket in SKILLS", ROLE)
        self.assertIn("comment on a lint-rule ticket", ROLE)
        self.assertIn("add a relates link between a lint-rule ticket and the pull request's ticket or a prevention "
                      "ticket", ROLE)
        self.assertIn("create nothing else", ROLE)
        self.assertIn("create a lint-rule ticket in SKILLS", MANAGED)
        self.assertIn("create nothing else", MANAGED)
        self.assertIn("create nothing else", PROMPT)

    def test_ticket_comment_reports_lint_rules(self):
        self.assertIn("lint rules <hooks named, Lint rule refs filed or linked, unfiled rules, repo not on shared lint "
                      "lines>", ROUTINE)
        self.assertIn("and the lint rules (hooks named as covering a finding", ROLE)

    def test_reason_is_recorded_in_a_decision_file(self):
        self.assertIn("docs/decisions/review-findings-need-checks.md", flat(FILING))
        decision = flat("docs/decisions/review-findings-need-checks.md")
        self.assertIn("Shared lint rules from repeated findings", decision)


if __name__ == "__main__":
    unittest.main()
