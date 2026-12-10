"""SKILLS-72: rules and roles name the current kill switch (LAB-1468), use patch mode (no scratch-branch dispatch),
leave the claim comment to the agent, and carry rule 1 as a per-role trial period with a record of who finished it.
Run: python3 -m unittest scripts.tests.test_rules_roles_current -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "rules").glob("*.md")) + sorted((ROOT / "roles").glob("*.md"))
RULES = (ROOT / "rules" / "coordinator-agent-rules.md").read_text()


def flat(text):
    return re.sub(r"\s+", " ", text)


def rule(n):
    return re.search(rf"^{n}\. (.*?)(?=^\d+\. |^## )", RULES, re.M | re.S).group(1)


class RulesAndRolesCurrent(unittest.TestCase):
    def test_no_old_kill_switch_or_scratch_branch(self):
        # Criterion 1's verify step: grep for NEXUS-1891 and scratch-branch in rules/ and roles/ returns nothing.
        for path in FILES:
            text = flat(path.read_text())
            with self.subTest(file=path.name):
                self.assertNotIn("NEXUS-1891", text)
                self.assertNotRegex(text, r"(?i)scratch[- ]branch")

    def test_kill_switch_is_lab_1468(self):
        self.assertIn("LAB-1468", rule(2))
        self.assertIn("coordinator-paused", rule(2))

    def test_rule_1_is_a_trial_period_per_role_with_a_record(self):
        r1 = flat(rule(1))
        self.assertIn("trial period per role", r1)
        self.assertIn("two clean runs", r1)
        self.assertRegex(r1, r"\*\*Finished the trial\*\*.*`coder`: since 23 Nov 2026")
        self.assertIn("A new role starts in its trial", r1)
        # The gate is named once so the Go Tickets cutover changes one line.
        self.assertEqual(flat(RULES).count("**Approval gate:**"), 1)

    def test_agent_writes_its_own_claim_comment(self):
        r12 = flat(rule(12))
        self.assertIn("you write the claim comment yourself", r12)
        self.assertNotIn("The coordinator writes the claim comment", r12)

    def test_pr_fixer_uses_patch_mode(self):
        text = flat((ROOT / "roles" / "pr-fixer.md").read_text())
        self.assertIn("patch mode", text)
        self.assertIn("replies.json", text)
        self.assertIn("merge_main", text)
        self.assertNotIn("Push the scratch branch", text)


if __name__ == "__main__":
    unittest.main()
