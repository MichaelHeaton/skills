"""The Woodpecker copy of the `checks` job runs the same steps as the GitHub Actions job (SKILLS-110).

Run: python3 -m unittest discover -s tests -v. Standard library only, so the files are read as text, not as YAML.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIONS = ROOT / ".github/workflows/checks.yml"
WOODPECKER = ROOT / ".woodpecker/checks.yaml"


def actions_steps(text):
    """(name, command) for each `- name:` step with a one-line `run:` in checks.yml, in order."""
    return re.findall(r"^\s+- name: (.+)\n\s+run: (.+)$", text, re.M)


def woodpecker_steps(text):
    """(GitHub step name from the comment, step name, command) for each step in .woodpecker/checks.yaml, in order."""
    return re.findall(r"^\s+# GitHub Actions step: (.+)\n\s+- name: (.+)\n(?:\s+(?!commands:)\S.*\n)*?"
                      r"\s+commands:\n\s+- (.+)$", text, re.M)


def dash_name(name):
    """A GitHub step name in lowercase-dash form, e.g. `Unit tests (tests/)` -> `unit-tests-tests`."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class WoodpeckerChecksMirror(unittest.TestCase):
    def setUp(self):
        self.actions = actions_steps(ACTIONS.read_text(encoding="utf-8"))
        self.woodpecker_text = WOODPECKER.read_text(encoding="utf-8")
        self.woodpecker = woodpecker_steps(self.woodpecker_text)

    def test_parsers_find_steps(self):
        # Guards the regexes: an empty list on both sides would make the mirror test pass on nothing.
        self.assertEqual(len(self.actions), 4)
        self.assertEqual(len(self.woodpecker), len(self.actions))

    def test_same_steps_same_commands_same_order(self):
        self.assertEqual([(name, cmd.strip()) for name, cmd in self.actions],
                         [(gh, cmd.strip()) for gh, _, cmd in self.woodpecker])

    def test_step_names_are_the_github_names_in_dash_form(self):
        for gh, name, _ in self.woodpecker:
            self.assertEqual(name.strip(), dash_name(gh), gh)

    def test_every_step_carries_the_loki_label(self):
        # docs/runbooks/woodpecker-enable-repo.md step 1 in homelab-infra: the label puts the pipeline number on logs.
        self.assertIn('ci.specterrealm.com/pipeline: "${CI_PIPELINE_NUMBER}"', self.woodpecker_text)
        self.assertEqual(self.woodpecker_text.count("backend_options: *labels"), len(self.actions))

    def test_internet_only_agent_and_no_secrets(self):
        # A top-level `labels:` would pick another agent; the LAN agent refuses pull requests anyway.
        self.assertIsNone(re.search(r"^labels:", self.woodpecker_text, re.M))
        self.assertNotIn("secrets", self.woodpecker_text)

    def test_runs_on_every_pull_request_and_manual(self):
        self.assertIn("- event: pull_request\n    branch: main\n", self.woodpecker_text)
        self.assertIn("- event: manual\n", self.woodpecker_text)
        self.assertNotIn("path:", self.woodpecker_text)

    def test_no_bare_brace_substitution(self):
        # LAB-1749: Woodpecker substitutes `${` in the whole file; only its own CI_ variables may appear unescaped.
        for match in re.finditer(r"(?<!\$)\$\{([^}]*)\}", self.woodpecker_text):
            self.assertRegex(match.group(1), r"^CI_[A-Z_]+$", match.group(0))


if __name__ == "__main__":
    unittest.main()
