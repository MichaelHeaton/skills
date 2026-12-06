"""LAB-1450: agents never write dates or times in ticket comments; the comment's own timestamp is the record.
Every role file and the shared rules carry the rule, and no role file tells agents to stamp a comment.
Run: python3 -m unittest scripts.tests.test_roles_no_comment_dates -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULE = "Don't write dates or times in ticket comments; the comment's own timestamp is the record. Name the run by its session id if needed."
ROLES = ["coder", "groomer", "ops-investigator", "pr-fixer", "pr-reviewer", "qa", "update-evaluator"]
# A stamp instruction: a claim/run/comment line told to carry a date or time.
STAMP = re.compile(
    r"(?is)(claim:[^\n]{0,80}<(time|date)|\brun\s*<(time|date)|until\s*<time|"
    r"(comment|claim)[^.\n]{0,80}\b(with|include|add|put|record|write)s?\b[^.\n]{0,40}\b(a\s+)?(date|time)\s*stamp|"
    r"(date|time)[- ]?stamp\w*\s+(every|each|the)\s+(claim\s+)?comment)"
)


class NoCommentDates(unittest.TestCase):
    def test_every_role_and_the_rules_carry_the_rule(self):
        for name in ROLES:
            text = " ".join((ROOT / "roles" / f"{name}.md").read_text().split())
            self.assertIn(RULE, text, f"roles/{name}.md lacks the no-dates rule")
        self.assertIn(RULE, " ".join((ROOT / "rules" / "coordinator-agent-rules.md").read_text().split()))

    def test_no_role_file_tells_agents_to_stamp_comments(self):
        paths = [ROOT / "roles" / f"{n}.md" for n in ROLES] + [ROOT / "rules" / "coordinator-agent-rules.md"]
        paths.append(ROOT / "profiles" / "managed-agents" / "agents" / "pr-reviewer.md")
        paths.append(ROOT / "docs" / "design" / "scheduled-coordinator.md")
        for p in paths:
            self.assertIsNone(STAMP.search(p.read_text()), f"{p.relative_to(ROOT)} tells agents to stamp comments with a date or time")

    def test_lint_catches_a_stamp_instruction(self):
        for bad in ("claim: coder, run <time Mountain>", "claim: run <id>, until <time Mountain>",
                    "Write the claim comment with a date stamp."):
            self.assertRegex(bad, STAMP)


if __name__ == "__main__":
    unittest.main()
