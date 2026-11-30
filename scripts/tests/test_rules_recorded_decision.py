"""Agents look for a decision already recorded on the ticket and its direct links before asking a person to decide.
The shared rules carry it (every role loads them), the coder routine carries it (it does not load them), and both
cover the stale-decision case.
Run: python3 -m unittest scripts.tests.test_rules_recorded_decision -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROLES = ["coder", "groomer", "ops-investigator", "pr-fixer", "pr-reviewer", "qa"]


def flat(rel):
    return " ".join((ROOT / rel).read_text().split())


def coder_routine():
    text = (ROOT / "profiles" / "routines" / "coder.md").read_text()
    return " ".join(re.search(r"```text\n(.*?)\n```", text, re.S).group(1).split())


class RecordedDecision(unittest.TestCase):
    def check(self, text, where):
        self.assertIn("every ticket it links to directly" if "rules" in where else "every directly linked ticket", text, where)
        self.assertIn("(blocks, blocked by, origin, relates)", text, where)
        self.assertRegex(text, r"cite it[^.]*act on it instead of asking", where)
        self.assertRegex(text, r"out of date or contradicted, ask, quoting it and saying what changed", where)

    def test_shared_rules_carry_it_in_the_wait_rule(self):
        rules = flat("rules/coordinator-agent-rules.md")
        rule9 = re.search(r"9\. \*\*Waits are exact\.\*\*(.*?)10\. \*\*", rules).group(1)
        self.check(rule9, "rules/coordinator-agent-rules.md")

    def test_every_role_loads_the_shared_rules(self):
        for name in ROLES:
            self.assertIn("../rules/coordinator-agent-rules.md", flat(f"roles/{name}.md"), name)

    def test_coder_routine_carries_it_in_the_stopping_rule(self):
        routine = coder_routine()
        stopping = re.search(r"Stopping rule(.*?)Never stop holding a lease", routine).group(1)
        self.check(stopping, "profiles/routines/coder.md")

    def test_coder_routine_checks_before_it_sets_the_wait(self):
        stopping = re.search(r"Stopping rule(.*?)Never stop holding a lease", coder_routine()).group(1)
        self.assertLess(stopping.index("every directly linked ticket"), stopping.index("first set a person wait"))


if __name__ == "__main__":
    unittest.main()
