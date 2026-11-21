"""Tests for scripts/lint_provenance.py. Run: python3 -m unittest discover -s tests -v

Each 'old behaviour' test is the ai-skills PR 904 problem: a source URL with no
record of which state was reviewed, or provenance placed in frontmatter.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import lint_provenance as lp  # noqa: E402

GOOD = "source: https://example.com/upstream/skills\nref: 4f2c9ab\ndate: 2026-11-21\n"


def make_skill(root, name="grill-me", record=None, frontmatter="name: grill-me\ndescription: Demo."):
    d = Path(root) / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\n{frontmatter}\n---\n\nBody.\n", encoding="utf-8")
    if record is not None:
        (d / "provenance.yaml").write_text(record, encoding="utf-8")
    return d


class LintProvenance(unittest.TestCase):
    def run_lint(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(tmp, **kw)
            return lp.lint(tmp)

    def test_complete_record_passes(self):
        self.assertEqual(self.run_lint(record=GOOD), [])

    def test_skill_without_provenance_passes(self):
        self.assertEqual(self.run_lint(), [])

    def test_missing_directory_passes(self):
        self.assertEqual(lp.lint("/nonexistent-skills-dir"), [])

    def test_old_behaviour_source_only_fails(self):
        # PR 904: adapted_from alone says where, not what was seen.
        problems = self.run_lint(record="source: https://example.com/upstream/skills\n")
        text = "\n".join(problems)
        self.assertIn("missing 'ref'", text)
        self.assertIn("missing 'date'", text)

    def test_old_behaviour_frontmatter_provenance_fails(self):
        fm = 'name: grill-me\ndescription: Demo.\nmetadata: {adapted_from: "https://example.com/x"}'
        problems = self.run_lint(frontmatter=fm)
        self.assertTrue(any("'metadata' in frontmatter" in p for p in problems))

    def test_adapted_keys_in_frontmatter_fail(self):
        fm = "name: grill-me\ndescription: Demo.\nadapted_from: https://example.com/x"
        problems = self.run_lint(frontmatter=fm)
        self.assertTrue(any("'adapted_from' in frontmatter" in p for p in problems))

    def test_moving_ref_fails(self):
        problems = self.run_lint(record=GOOD.replace("4f2c9ab", "main"))
        self.assertTrue(any("moving name" in p for p in problems))

    def test_bad_date_fails(self):
        problems = self.run_lint(record=GOOD.replace("2026-11-21", "21 Nov 2026"))
        self.assertTrue(any("ISO date" in p for p in problems))

    def test_non_https_source_fails(self):
        problems = self.run_lint(record=GOOD.replace("https://", "git@"))
        self.assertTrue(any("https URL" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
