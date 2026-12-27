"""One shared Hand step rule; the roles, rules and project templates point to it.
Run: python3 -m unittest scripts.tests.test_hand_steps_shared_rule -v"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULE = "rules/hand-steps.md"
POINTERS = [
    "roles/coder.md",
    "roles/groomer.md",
    "rules/coordinator-agent-rules.md",
    "rules/reason-classes.md",
    "profiles/routines/coder.md",
    "profiles/claude-projects/_template.md",
    "profiles/claude-projects/_template-club.md",
    "skills/groom/SKILL.md",
]


def flat(rel):
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


class SharedHandStepRule(unittest.TestCase):
    def test_the_rule_holds_the_four_steps_in_order(self):
        text = flat(RULE)
        starts = ["1. An agent can do it now", "2. A check that only reads", "3. A machine can do it",
                  "4. Nobody else holds the right"]
        positions = [text.index(start) for start in starts]
        self.assertEqual(positions, sorted(positions))

    def test_read_only_runbooks_and_merges_are_not_hand_steps(self):
        text = flat(RULE)
        never = text.split("Never a Hand step:", 1)[1].split("###", 1)[0]
        self.assertIn("`mutates: false`", never)
        self.assertIn("An agent that holds the tool for it starts it", never)
        self.assertIn("Merging a pull request", never)

    def test_only_the_rule_writes_the_extra_line(self):
        hits = [p.relative_to(ROOT).as_posix()
                for d in ("roles", "rules", "profiles", "skills")
                for p in (ROOT / d).rglob("*.md")
                if "Who could do this" in p.read_text(encoding="utf-8")]
        self.assertEqual(hits, [RULE])

    def test_headless_runs_of_the_writing_roles_load_the_rule(self):
        for rel in ("roles/coder.md", "roles/groomer.md"):
            with self.subTest(rel):
                front = (ROOT / rel).read_text(encoding="utf-8").split("\n---\n", 1)[0]
                reads = next(line for line in front.splitlines() if line.startswith("reads: ["))
                self.assertIn(RULE, reads)

    def test_every_writer_of_hand_steps_points_to_the_rule(self):
        for rel in POINTERS:
            with self.subTest(rel):
                self.assertIn("hand-steps.md", flat(rel))


if __name__ == "__main__":
    unittest.main()
