"""The iris-tickets skill states the work-type rules and its eval scenarios cover both outcomes.
Run: python3 -m unittest scripts.tests.test_skill_iris_tickets -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "skills" / "iris-tickets" / "SKILL.md").read_text()
TEXT = re.sub(r"\s+", " ", RAW)
SCENARIOS = json.loads((ROOT / "evals" / "iris-tickets" / "scenarios.json").read_text())
WORK_TYPE_SCENARIOS = [s for s in SCENARIOS if "expect_work_type" in s]
LINK_SCENARIOS = [s for s in SCENARIOS if "links_reference" in s]
LINKS = (ROOT / "skills" / "iris-tickets" / "references" / "links.md").read_text()
PATHS = ("/tickets/<REF>", "/tickets/projects/<PRJ>", "/tickets/spaces/<KEY>", "/crm/contacts/<contact-id>",
         "/wiki/<wiki-id>/page/<page-path>", "/catalog/<product-id>", "/files/<file-id>/content")


class IrisTicketsSkill(unittest.TestCase):
    def test_frontmatter_is_name_and_description_only(self):
        head = RAW.split("---")[1]
        keys = [l.split(":")[0] for l in head.strip().splitlines()]
        self.assertEqual(keys, ["name", "description"])
        self.assertIn("name: iris-tickets", head)

    def test_always_sets_work_type(self):
        self.assertIn("**Always set `work_type`.**", TEXT)

    def test_interrupts_and_friction_are_unplanned_not_internal_projects(self):
        self.assertIn("Anything that interrupts planned work is `unplanned_work`", TEXT)
        self.assertIn("friction you pick up on the spot", TEXT)
        self.assertIn("not `internal_projects`", TEXT)

    def test_rule_2_is_limited_to_work_that_takes_you_off_the_plan(self):
        self.assertIn("has to be handled now and takes you off the planned task", TEXT)
        self.assertNotIn("arrives while other work is in flight", TEXT)
        self.assertIn("reaches you in the middle of other work and is for later", TEXT)

    def test_names_the_four_iris_work_types(self):
        for value in ("business_projects", "internal_projects", "changes", "unplanned_work"):
            self.assertIn(f"`{value}`:", TEXT)
        self.assertNotIn("customer or project type", TEXT)

    def test_prevention_and_recurrence_are_not_claimed(self):
        self.assertIn("depend on fields that Iris has not defined yet", TEXT)
        self.assertIn("says nothing about them until those fields exist", TEXT)

    def test_no_ticket_references_under_skills_or_evals(self):
        # Sample data may use the neutral prefixes below; a real ticket key (LAB-, NEXUS-, ...) must not creep back in.
        pattern = re.compile(r"\b[A-Z][A-Z0-9]+-[0-9]+\b")
        allowed_prefixes = ("EX-", "ABC-", "XYZ-", "ADR-")
        allowed_exact = {"PRJ-7"}
        root = Path(__file__).resolve().parents[2]
        suffixes = {".md", ".json", ".yaml", ".yml", ".py", ".sh", ".txt"}
        for folder in ("skills", "evals"):
            for path in sorted((root / folder).rglob("*")):
                if path.suffix not in suffixes or "__pycache__" in path.parts:
                    continue
                for ref in pattern.findall(path.read_text(encoding="utf-8", errors="ignore")):
                    with self.subTest(file=str(path.relative_to(root)), ref=ref):
                        self.assertTrue(ref in allowed_exact or ref.startswith(allowed_prefixes), f"ticket-style reference {ref}")

    def test_scenarios_cover_unplanned_and_planned(self):
        expected = {s["expect_work_type"] for s in WORK_TYPE_SCENARIOS}
        self.assertEqual(expected, {"unplanned_work", "internal_projects"})
        planned = [x for x in WORK_TYPE_SCENARIOS if x["expect_work_type"] == "internal_projects"]
        self.assertGreaterEqual(len(planned), 2)  # includes a mid-task request for later work
        self.assertTrue(all(s["prompt"] and s["name"] for s in SCENARIOS))

    def test_links_reference_lists_each_path_and_no_site_address(self):
        for path in PATHS:
            self.assertIn(f"`{path}`", LINKS)
        self.assertNotIn("://", LINKS)

    def test_skill_links_the_reference_and_forbids_guessing(self):
        self.assertIn("(references/links.md)", TEXT)
        self.assertIn("give the ref without a link", TEXT)

    def test_link_scenarios_carry_the_current_reference(self):
        # A fixture run has no tools, so the scenario stands in for reading the reference file.
        self.assertEqual(len(LINK_SCENARIOS), 2)
        for scenario in LINK_SCENARIOS:
            self.assertEqual(scenario["links_reference"], LINKS)


if __name__ == "__main__":
    unittest.main()
