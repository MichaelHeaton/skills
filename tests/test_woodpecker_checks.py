"""The Woodpecker `checks` pipeline runs the lints and both unit-test suites on every pull request.

Run: python3 -m unittest discover -s tests -v. Standard library only, so the file is read as text, not as YAML.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WOODPECKER = ROOT / ".woodpecker/checks.yaml"

EXPECTED_STEPS = [
    ("provenance-lint", "python3 scripts/lint_provenance.py"),
    ("claude-project-profiles-lint", "python3 scripts/claude_projects.py lint"),
    ("unit-tests-tests", "python3 -m unittest discover -s tests -v"),
    ("unit-tests-scripts-tests", "python3 -m unittest discover -s scripts/tests -v"),
]


def woodpecker_steps(text):
    """(step name, first command) for each step in .woodpecker/checks.yaml, in order."""
    return re.findall(r"^\s+- name: (.+)\n(?:\s+(?!commands:)\S.*\n)*?\s+commands:\n\s+- (.+)$", text, re.M)


class WoodpeckerChecks(unittest.TestCase):
    def setUp(self):
        self.text = WOODPECKER.read_text(encoding="utf-8")
        self.steps = woodpecker_steps(self.text)

    def test_runs_the_lints_and_both_test_suites_in_order(self):
        self.assertEqual([(name.strip(), cmd.strip()) for name, cmd in self.steps], EXPECTED_STEPS)

    def test_every_step_carries_the_loki_label(self):
        # docs/runbooks/woodpecker-enable-repo.md step 1 in homelab-infra: the label puts the pipeline number on logs.
        self.assertIn('ci.specterrealm.com/pipeline: "${CI_PIPELINE_NUMBER}"', self.text)
        self.assertEqual(self.text.count("backend_options: *labels"), len(EXPECTED_STEPS))

    def test_internet_only_agent_and_no_secrets(self):
        # A top-level `labels:` would pick another agent; the LAN agent refuses pull requests anyway.
        self.assertIsNone(re.search(r"^labels:", self.text, re.M))
        self.assertNotIn("secrets", self.text)

    def test_runs_on_every_pull_request_and_manual(self):
        self.assertIn("- event: pull_request\n    branch: main\n", self.text)
        self.assertIn("- event: manual\n", self.text)
        self.assertNotIn("path:", self.text)

    def test_no_bare_brace_substitution(self):
        # Woodpecker substitutes `${` in the whole file; only its own CI_ variables may appear unescaped.
        for match in re.finditer(r"(?<!\$)\$\{([^}]*)\}", self.text):
            self.assertRegex(match.group(1), r"^CI_[A-Z_]+$", match.group(0))

    def test_no_github_actions_workflow(self):
        # Personal repos run CI on Woodpecker only (GLOSSARY.md#approved-runner).
        workflows = ROOT / ".github/workflows"
        self.assertEqual(sorted(workflows.glob("*.y*ml")) if workflows.exists() else [], [])


if __name__ == "__main__":
    unittest.main()
