"""Risk is settled before a pull request goes up: the groomer splits a risky ticket into ordered children, the coder
sends whole changes only and mitigates each break mode with a test or an earlier pull request, descriptions open
with the risk, and the reviewer blocks an unmitigated one. Run: python3 -m unittest scripts.tests.test_roles_risk_first -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def text(path):
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))


class RiskFirst(unittest.TestCase):
    def test_auto_merge_is_the_default_and_an_owner_merge_needs_a_reason(self):
        for path in ("roles/groomer.md", "skills/groom/SKILL.md", "roles/coder.md", "profiles/routines/coder.md"):
            with self.subTest(path=path):
                self.assertRegex(text(path), r"auto-merge")
                self.assertRegex(text(path), r"(owner's|Michael's) merge needs a stated reason|"
                                             r"needs the owner's merge says why")

    def test_an_owner_merge_is_only_for_a_listed_reason_and_a_path_is_not_one(self):
        template = text("roles/coder-reference/pr-description.md")
        rule = template.split("## The merge line", 1)[1]
        for part in ("The normal line is `auto-merge after CI and the reviewer pass`", "the ticket says the pull request needs the owner's merge, and an owner path is not the only reason it gives",
                     "it touches Vault, sign-in, permissions, a database or a host", "it changes what merges without him",
                     '"It touches an owner path" is not a reason on its own'):
            self.assertIn(part, rule)
        self.assertIn("Always give a level", template)
        for path in ("roles/coder.md", "roles/groomer.md", "profiles/routines/coder.md", "skills/groom/SKILL.md"):
            with self.subTest(path=path):
                self.assertRegex(text(path), r"(?i)an owner path alone is not (one|a reason)")
                self.assertNotRegex(text(path), r"risk that stays medium|workflow (change|file) (in a repository )?where his merge is the rule")
        for path in ("roles/coder.md", "roles/groomer.md"):
            self.assertIn("(coder-reference/pr-description.md#the-merge-line)", text(path))
        self.assertIn('"The merge line" of roles/coder-reference/pr-description.md', text("profiles/routines/coder.md"))
        self.assertIn("Every description gives a risk level", text("roles/coder.md"))

    def test_groomer_splits_a_risky_ticket_into_ordered_children(self):
        t = text("skills/groom/SKILL.md")
        self.assertIn("safe to merge alone, undone by a revert", t)
        self.assertIn("backup with a tested restore, add, fill and verify, remove the old", t)
        self.assertIn("parent is handed back as class `too big`", t)

    def test_a_refused_risk_field_edit_does_not_stop_grooming(self):
        t = text("roles/groomer.md")
        self.assertIn("writing the rating in the comment", t)
        self.assertIn("a refused risk-field edit is not a failed Iris call", t)
        self.assertIn("risk fields (`risk_data`, `risk_recovery`, `risk_node`;", t)

    def test_coder_sends_whole_changes_and_hands_back_oversize_work(self):
        for path in ("roles/coder.md", "profiles/routines/coder.md"):
            with self.subTest(path=path):
                t = text(path)
                self.assertIn("Never send a change as parts split by file or by size", t)
                self.assertRegex(t, r"hand (the ticket|it) back to the groomer")

    def test_coder_mitigates_before_it_ships(self):
        for path in ("roles/coder.md", "profiles/routines/coder.md"):
            with self.subTest(path=path):
                self.assertIn("A break mode only described in the", text(path))

    def test_descriptions_open_with_the_risk(self):
        template = (ROOT / "roles/coder-reference/pr-description.md").read_text(encoding="utf-8")
        block = template.split("```markdown\n", 1)[1]
        self.assertTrue(block.startswith("## Risk: low|medium|high\n"))
        self.assertLess(block.index("## Risk:"), block.index("## Summary"))
        self.assertIn("coder-reference/pr-description.md", text("roles/coder.md"))
        self.assertIn("the first line is `## Risk: low|medium|high`", text("profiles/routines/coder.md"))

    def test_reviewer_blocks_an_unmitigated_risk(self):
        for path in ("roles/pr-reviewer.md", "profiles/routines/pr-reviewer.md",
                     "profiles/managed-agents/agents/pr-reviewer.md"):
            with self.subTest(path=path):
                t = text(path)
                self.assertRegex(t, r"Unmitigated risk")
                self.assertRegex(t, r"blocks the verdict")


if __name__ == "__main__":
    unittest.main()
