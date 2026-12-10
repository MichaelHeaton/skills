"""Every skill stays portable: kebab-case id, frontmatter that names it, and no harness paths or tool syntax.
Run: python3 -m unittest scripts.tests.test_skill_portable -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
HARNESS = re.compile(r"\.claude/|\.copilot/|\.config/opencode|mcp__|Skill\(")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def frontmatter(text):
    """The lines between the first two `---` markers, or None when there is no block."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    block = []
    for line in lines[1:]:
        if line.strip() == "---":
            return block
        block.append(line)
    return None


def field(block, key):
    for line in block:
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip()
    return None


class SkillPortableTest(unittest.TestCase):
    def test_every_skill_folder_has_a_skill_file(self):
        for folder in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
            with self.subTest(skill=folder.name):
                self.assertTrue((folder / "SKILL.md").is_file(), "SKILL.md is missing")

    def test_id_is_kebab_case(self):
        for folder in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
            with self.subTest(skill=folder.name):
                self.assertRegex(folder.name, ID)

    def test_frontmatter_names_the_skill(self):
        for file in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=file.parent.name):
                block = frontmatter(file.read_text(encoding="utf-8"))
                self.assertIsNotNone(block, "frontmatter must start on line 1")
                self.assertEqual(field(block, "name"), file.parent.name)
                self.assertTrue(field(block, "description"), "description is missing or empty")

    def test_no_harness_paths_or_tool_syntax(self):
        for file in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=file.parent.name):
                for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                    self.assertIsNone(
                        HARNESS.search(line),
                        f"{file}:{number}: harness-specific path or tool syntax",
                    )


if __name__ == "__main__":
    unittest.main()
