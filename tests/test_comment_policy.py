"""The comment policy lives in one file, skills/comment-check/policy.md, and everything else points at it.

The coder and the PR reviewer (routine prompts and roles) and the comment-check skill name the file. No other
instruction file copies its text: any run of COPY_WORDS words from the policy found elsewhere fails, so a rule
changed in the policy cannot drift from a stale copy.
Run: python3 -m unittest tests.test_comment_policy -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "skills" / "comment-check" / "policy.md"
POLICY_REF = "skills/comment-check/policy.md"
COPY_WORDS = 8
READERS = ("profiles/routines/coder.md", "roles/coder.md", "profiles/routines/pr-reviewer.md", "roles/pr-reviewer.md")


def runs(text, n=COPY_WORDS):
    """Every run of n consecutive words, lowercased, with markup and punctuation dropped."""
    words = re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def copies(policy_text, other_text):
    return sorted(runs(policy_text) & runs(other_text))


def instruction_files():
    """Every file an agent or a person reads as instructions or docs, except the policy itself."""
    found = [*ROOT.glob("*.md"), *ROOT.glob("skills/**/*.md"), *ROOT.glob("roles/**/*.md"),
             *ROOT.glob("rules/**/*.md"), *ROOT.glob("profiles/**/*.md"), *ROOT.glob("docs/**/*.md"),
             ROOT / ".pre-commit-hooks.yaml"]
    return sorted(p for p in found if p.resolve() != POLICY.resolve())


class Policy(unittest.TestCase):
    def test_has_keep_delete_and_move_sections(self):
        text = POLICY.read_text(encoding="utf-8")
        for heading in ("## Keep", "## Delete", "## Move"):
            with self.subTest(heading=heading):
                self.assertRegex(text, rf"(?m)^{heading}$")

    def test_comment_check_skill_points_at_the_policy(self):
        self.assertIn("[policy.md](policy.md)", (ROOT / "skills" / "comment-check" / "SKILL.md").read_text())

    def test_coder_and_reviewer_name_the_policy_file(self):
        for name in READERS:
            with self.subTest(file=name):
                self.assertIn(POLICY_REF, (ROOT / name).read_text(encoding="utf-8"))


class NoCopies(unittest.TestCase):
    def test_no_other_file_copies_the_policy(self):
        policy = POLICY.read_text(encoding="utf-8")
        found = {}
        for path in instruction_files():
            hit = copies(policy, path.read_text(encoding="utf-8"))
            if hit:
                found[str(path.relative_to(ROOT))] = hit[:3]
        self.assertEqual(found, {})

    def test_a_seeded_copy_is_caught(self):
        policy = POLICY.read_text(encoding="utf-8")
        line = next(l for l in policy.splitlines() if l.startswith("- ") and len(l.split()) > COPY_WORDS + 2)
        seeded = f"# Some skill\n\nUnrelated text first.\n\n{line.upper()}\n"
        self.assertTrue(copies(policy, seeded))

    def test_unrelated_text_and_short_overlaps_pass(self):
        policy = POLICY.read_text(encoding="utf-8")
        self.assertEqual(copies(policy, "Each comment earns its place. Read the policy file first, every run."), [])


if __name__ == "__main__":
    unittest.main()
