"""Every review answers the four merge-train conditions on one fixed line, defined by the layout file's
merge_conditions_regex. A script reads that line, so anything but a whole, exact one is refused.
Run: python3 -m unittest scripts.tests.test_pr_review_merge_conditions -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text):
    return re.sub(r"\s+", " ", text).replace("`", "")


LAYOUT = read("roles/pr-review-layout.md")
SPEC = json.loads(re.search(r"^```json\n(.*?)\n```$", LAYOUT, re.S | re.M).group(1))
EXAMPLE = re.search(r"^```markdown\n(.*?)\n```$", LAYOUT, re.S | re.M).group(1)
PREFIX = "**Merge conditions:**"
NAMES = ("access", "data", "merge-train", "irreversible")
GOOD = "**Merge conditions:** access=no · data=no · merge-train=yes · irreversible=no"


def accepted(line):
    return re.search(SPEC["merge_conditions_regex"], line, re.M) is not None


class TheLine(unittest.TestCase):
    def test_accepts_a_good_line_with_any_answers(self):
        self.assertTrue(accepted(GOOD))
        self.assertTrue(accepted(f"x\n{GOOD.replace('=no', '=yes')}\nx"))

    def test_refuses_a_line_with_an_answer_removed(self):
        for name in NAMES:
            with self.subTest(name):
                self.assertFalse(accepted(re.sub(rf"{name}=(yes|no)", f"{name}=", GOOD)))
                self.assertFalse(accepted(re.sub(rf"( · )?{name}=(yes|no)", "", GOOD)))

    def test_refuses_a_misspelled_or_altered_line(self):
        for bad in ("", GOOD.replace("Merge conditions", "Merge condition"), GOOD.replace("access", "acess"),
                    GOOD.replace("merge-train", "merge train"), GOOD.replace("=yes", "=maybe"),
                    GOOD.replace("=yes", "=Yes"), GOOD + " (unsure)", "> " + GOOD, GOOD + " · extra=no",
                    GOOD.replace("access=no · data=no", "data=no · access=no"), GOOD.replace(" · ", ", ")):
            with self.subTest(bad):
                self.assertFalse(accepted(bad))

    def test_the_layout_sample_has_exactly_one_good_line_under_the_door(self):
        lines = [line for line in EXAMPLE.splitlines() if line.strip()]
        self.assertTrue(accepted(lines[2]), lines[2])
        self.assertEqual(sum(line.startswith(PREFIX) for line in lines), 1)
        self.assertEqual(SPEC["layout"][1:3], ["**Door:**", PREFIX])

    def test_block_version_is_one_pr_review_post_knows(self):
        self.assertEqual(SPEC["version"], 2)
        self.assertNotIn(PREFIX, SPEC["required_headings"])

    def test_line_is_not_read_as_a_verdict_door_or_finding_row(self):
        patterns = [SPEC["verdict_regex"], SPEC["door_regex"], *(row["regex"] for row in SPEC["rows"])]
        for pattern in patterns:
            with self.subTest(pattern):
                self.assertIsNone(re.search(pattern, GOOD, re.M))


class WhoWritesIt(unittest.TestCase):
    def test_layout_names_the_four_conditions_and_says_yes_when_unsure(self):
        section = flat(re.search(r"^## Merge conditions line\n(.*?)(?=^## )", LAYOUT, re.S | re.M).group(1))
        for name in NAMES:
            self.assertIn(f"| {name} |", section)
        self.assertIn("When unsure, answer yes", section)

    def test_each_name_points_to_its_condition_in_the_at_stake_rule(self):
        rule = re.findall(r"^[1-4]\. `([a-z]+)`:", read("rules/at-stake.md"), re.M)
        section = flat(re.search(r"^## Merge conditions line\n(.*?)(?=^## )", LAYOUT, re.S | re.M).group(1))
        self.assertIn("(../rules/at-stake.md)", section)
        for number, (name, condition) in enumerate(zip(NAMES, rule, strict=True), 1):
            with self.subTest(name):
                self.assertIn(f"| {name} | {number} {condition} |", section)

    def test_every_reviewer_prompt_asks_for_the_line_and_yes_when_unsure(self):
        for rel in ("roles/pr-reviewer.md", "profiles/routines/pr-reviewer.md"):
            with self.subTest(rel):
                text = flat(read(rel))
                self.assertIn("merge conditions line", text)
                self.assertIn("when unsure, yes", text)

    def test_the_format_is_defined_only_in_the_layout_file(self):
        for rel in ("roles/pr-reviewer.md", "profiles/routines/pr-reviewer.md",
                    "profiles/managed-agents/agents/pr-reviewer.md"):
            with self.subTest(rel):
                self.assertNotIn("merge-train=", read(rel))


if __name__ == "__main__":
    unittest.main()
