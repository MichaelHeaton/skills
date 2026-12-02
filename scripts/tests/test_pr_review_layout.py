"""LAB-1617: roles/pr-review-layout.md is the one source of the PR review format. Its machine-readable block must parse
and agree with its prose, and the reviewer prompts must link to it instead of restating the layout.
Run: python3 -m unittest scripts.tests.test_pr_review_layout -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYOUT_PATH = "roles/pr-review-layout.md"
LAYOUT = (ROOT / LAYOUT_PATH).read_text(encoding="utf-8")
PROMPTS = {
    "role": (ROOT / "roles/pr-reviewer.md").read_text(encoding="utf-8"),
    "managed": (ROOT / "profiles/managed-agents/agents/pr-reviewer.md").read_text(encoding="utf-8"),
}
SEVERITIES = ("Important", "Practice", "Nit", "Pre-existing", "Fixed")


def fenced(lang):
    blocks = re.findall(rf"^```{lang}\n(.*?)\n```$", LAYOUT, re.S | re.M)
    assert len(blocks) == 1, f"expected one ```{lang} block in {LAYOUT_PATH}, found {len(blocks)}"
    return blocks[0]


def section(title):
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", LAYOUT, re.S | re.M)
    assert match, f"no '## {title}' section in {LAYOUT_PATH}"
    return match.group(1)


def prose_rows():
    """The severity table in the prose: {prefix: (counted, allows)}."""
    rows = {}
    for line in section("Severity rows").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = (cells[2] == "yes", cells[3])
    return rows


SPEC = json.loads(fenced("json"))
EXAMPLE = fenced("markdown")


class MachineBlock(unittest.TestCase):
    def test_block_parses_with_the_expected_keys(self):
        for key in ("version", "required_headings", "layout", "findings_table_header", "rows", "door_regex", "doors",
                    "verdict_regex", "verdicts"):
            self.assertIn(key, SPEC)

    def test_every_prose_prefix_is_in_the_block_and_back(self):
        prose = prose_rows()
        self.assertEqual(set(prose), {r["prefix"] for r in SPEC["rows"]})
        for row in SPEC["rows"]:
            with self.subTest(row["prefix"]):
                self.assertEqual(prose[row["prefix"]], (row["counted"], row["allows"]))

    def test_all_five_severities_are_named(self):
        self.assertEqual([r["severity"] for r in SPEC["rows"]], list(SEVERITIES))
        self.assertEqual([r["severity"] for r in SPEC["rows"] if not r["counted"]], ["Fixed"])

    def test_icon_key_names_every_finding_prefix(self):
        icons = section("Icon key")
        for row in SPEC["rows"]:
            if row["counted"]:
                self.assertIn(row["prefix"], icons)

    def test_row_regexes_match_their_own_row_only(self):
        for row in SPEC["rows"]:
            with self.subTest(row["prefix"]):
                pattern = re.compile(row["regex"], re.M)
                self.assertTrue(pattern.search(f"| {row['prefix']} | x | `a.py:1` |"))
                for other in SPEC["rows"]:
                    if other is not row:
                        self.assertFalse(pattern.search(f"| {other['prefix']} | x | `a.py:1` |"))

    def test_verdict_regex_and_verdicts_agree(self):
        pattern = re.compile(SPEC["verdict_regex"], re.M)
        for verdict in SPEC["verdicts"]:
            self.assertEqual(pattern.findall(f"x\nVerdict: {verdict}\n"), [verdict])
            self.assertIn(f"`Verdict: {verdict}`", LAYOUT)
        self.assertEqual(set(SPEC["verdicts"].values()), {"APPROVE", "REQUEST_CHANGES"})
        self.assertEqual({r["allows"] for r in SPEC["rows"]}, set(SPEC["verdicts"]))
        self.assertFalse(pattern.search("Verdict: ready for Michael"))


class DoorLine(unittest.TestCase):
    # LAB-1616: the Door / Blast radius line under the TL;DR, mapped to Iris risk_recovery.
    def test_door_follows_tldr_in_the_layout(self):
        self.assertEqual(SPEC["layout"][:2], ["**TL;DR:**", "**Door:**"])
        lines = [line for line in EXAMPLE.splitlines() if line.strip()]
        self.assertTrue(lines[0].startswith("**TL;DR:**"))
        self.assertRegex(lines[1], SPEC["door_regex"])

    def test_door_regex(self):
        pattern = re.compile(SPEC["door_regex"], re.M)
        self.assertEqual(pattern.findall("**Door:** one-way (restore from backup) · **Blast radius:** data"),
                         ["one-way"])
        self.assertEqual(pattern.findall("**Door:** two-way (revert the PR) · **Blast radius:** docs"), ["two-way"])
        for bad in ("**Door:** maybe (x) · **Blast radius:** docs", "**Door:** two-way · **Blast radius:** docs",
                    "**Door:** two-way (x) · **Blast radius:** two words"):
            self.assertFalse(pattern.search(bad), bad)

    def test_doors_map_every_risk_recovery_value_once(self):
        values = [v for door in SPEC["doors"].values() for v in door]
        self.assertEqual(sorted(values), ["auto_revert", "backup_restore", "manual_fix", "unrecoverable"])
        prose = section("Door and blast radius")
        for door, recoveries in SPEC["doors"].items():
            row = next(line for line in prose.splitlines() if line.startswith(f"| {door} |"))
            for value in recoveries:
                self.assertIn(f"`{value}`", row)

    def test_unmitigated_one_way_door_is_important(self):
        prose = section("Door and blast radius")
        self.assertIn("A one-way door with no rollback step or approval note", prose)
        self.assertIn("`🔴 Important` finding", prose)
        self.assertIn("`REVIEW.md` still wins where it says more", prose)


class ExampleBody(unittest.TestCase):
    def test_example_has_the_layout_in_order(self):
        positions = [EXAMPLE.find(marker) for marker in SPEC["layout"]]
        self.assertNotIn(-1, positions, SPEC["layout"])
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(EXAMPLE.startswith("**TL;DR:**"))
        self.assertIn(SPEC["findings_table_header"], EXAMPLE)

    def test_example_has_one_verdict_line_last(self):
        self.assertEqual(len(re.findall(SPEC["verdict_regex"], EXAMPLE, re.M)), 1)
        self.assertRegex(EXAMPLE.strip().splitlines()[-1], SPEC["verdict_regex"])

    def test_required_headings_are_in_the_layout(self):
        self.assertTrue(set(SPEC["required_headings"]) <= set(SPEC["layout"]))


class PromptsLinkHere(unittest.TestCase):
    def test_prompts_link_to_the_layout_file(self):
        for name, text in PROMPTS.items():
            with self.subTest(name):
                self.assertTrue("pr-review-layout.md" in text, f"{name} does not link to {LAYOUT_PATH}")

    def test_prompts_do_not_restate_the_layout(self):
        for name, text in PROMPTS.items():
            with self.subTest(name):
                for restated in (SPEC["findings_table_header"], "<details><summary>Details</summary>",
                                 "runbook post-pr-review", "runbook `post-pr-review` (\"Body layout\")"):
                    self.assertFalse(restated in text, f"{name} still restates the layout: {restated!r}")


if __name__ == "__main__":
    unittest.main()
