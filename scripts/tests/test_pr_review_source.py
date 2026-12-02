"""LAB-1619: every review finding names its Source: a documented rule, a ticket criterion, or judgement. The layout
file defines the column and its three forms, and every reviewer prompt asks for it on the row and the line comment.
Run: python3 -m unittest scripts.tests.test_pr_review_source -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = (ROOT / "roles/pr-review-layout.md").read_text(encoding="utf-8")
SPEC = json.loads(re.search(r"^```json\n(.*?)\n```$", LAYOUT, re.S | re.M).group(1))
EXAMPLE = re.search(r"^```markdown\n(.*?)\n```$", LAYOUT, re.S | re.M).group(1)
FORMS = ["<file>: <rule>", "ticket: criterion <n>", "judgement"]


def flat(rel):
    return re.sub(r"\s+", " ", (ROOT / rel).read_text(encoding="utf-8"))


PROMPTS = {
    "role": flat("roles/pr-reviewer.md"),
    "managed": flat("profiles/managed-agents/agents/pr-reviewer.md"),
    "routine": flat("profiles/routines/pr-reviewer.md"),
}


class LayoutSourceColumn(unittest.TestCase):
    def test_header_has_a_source_column(self):
        self.assertEqual(SPEC["findings_table_header"], "| | Finding | Where | Source |")
        self.assertIn(SPEC["findings_table_header"], EXAMPLE)

    def test_block_lists_the_three_forms(self):
        self.assertEqual(SPEC["source_forms"], FORMS)

    def test_prose_names_the_three_forms(self):
        for form in FORMS:
            self.assertIn(f"`{form}`", LAYOUT, form)

    def test_every_example_finding_row_has_four_cells(self):
        rows = [line for line in EXAMPLE.splitlines()
                if any(re.match(r["regex"], line) for r in SPEC["rows"])]
        self.assertTrue(rows)
        for line in rows:
            with self.subTest(line):
                self.assertEqual(len(line.strip().strip("|").split("|")), 4)

    def test_row_prefixes_are_unchanged(self):
        self.assertEqual([r["prefix"] for r in SPEC["rows"]],
                         ["🔴 Important", "🟠 Practice", "🟡 Nit", "⚪ Pre-existing", "✅ Fixed"])


class PromptsAskForSource(unittest.TestCase):
    def test_every_prompt_requires_a_source_on_row_and_line_comment(self):
        for name, text in PROMPTS.items():
            with self.subTest(name):
                self.assertIn("LAB-1619", text)
                self.assertRegex(text, r"Source")
                self.assertRegex(text, r"line comment")
                for form in FORMS:
                    self.assertIn(form, text, f"{name} lacks the form {form!r}")

    def test_rule_is_quoted_or_named_not_paraphrased(self):
        for name, text in PROMPTS.items():
            with self.subTest(name):
                self.assertIn("not paraphrase", text)

    def test_source_agrees_with_the_judgement_mark(self):
        for name in ("role", "managed", "routine"):
            with self.subTest(name):
                self.assertRegex(PROMPTS[name], r"Source `judgement` if and only if")

    def test_routine_writes_the_four_column_header(self):
        self.assertIn(SPEC["findings_table_header"], PROMPTS["routine"])

    def test_role_keeps_checkable_and_class_marks(self):
        for kept in ("`checkable`", "`judgement`", "fix-at"):
            self.assertIn(kept, PROMPTS["role"])


if __name__ == "__main__":
    unittest.main()
