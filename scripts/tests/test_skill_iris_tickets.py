"""The iris-tickets skill names the values other tools read, and its eval scenarios cover each of them.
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

WORK_TYPES = ("business_projects", "internal_projects", "changes", "unplanned_work")


class IrisTicketsSkill(unittest.TestCase):
    def test_frontmatter_is_name_and_description_only(self):
        head = RAW.split("---")[1]
        keys = [l.split(":")[0] for l in head.strip().splitlines()]
        self.assertEqual(keys, ["name", "description"])
        self.assertIn("name: iris-tickets", head)

    def test_names_the_four_iris_work_types(self):
        self.assertIn("Set `work_type` on every ticket", TEXT)
        for value in WORK_TYPES:
            self.assertIn(f"`{value}`:", TEXT)

    def test_checks_the_pull_request_of_a_ticket_left_at_pr_open(self):
        self.assertIn("if it merged, record the merge and move the ticket on", TEXT)

    def test_says_which_session_wrote_under_a_persons_name(self):
        self.assertIn("say in the comment which session you are", TEXT)

    def test_labels_hand_steps(self):
        for label in ("needs-lan-cli", "needs-active-session"):
            self.assertIn(f"`{label}`", TEXT)

    def test_prevention_and_recurrence_are_not_claimed(self):
        self.assertIn("depend on fields that Iris has not defined yet", TEXT)
        self.assertIn("says nothing about them until those fields exist", TEXT)

    def test_stays_short(self):
        self.assertLess(len(RAW.split()), 450)

    def test_no_ticket_references_under_skills_or_evals(self):
        # Sample data may use the neutral prefixes below; a real ticket key (LAB-, NEXUS-, ...) must not creep back in.
        pattern = re.compile(r"\b[A-Z][A-Z0-9]+-[0-9]+\b")
        allowed_prefixes = ("EX-", "DEMO-", "ABC-", "XYZ-", "ADR-")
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

    def test_scenarios_cover_every_work_type(self):
        expected = {s["expect_work_type"] for s in WORK_TYPE_SCENARIOS}
        self.assertEqual(expected, set(WORK_TYPES))
        planned = [x for x in WORK_TYPE_SCENARIOS if x["expect_work_type"] == "internal_projects"]
        self.assertGreaterEqual(len(planned), 2)  # includes a mid-task request for later work
        self.assertTrue(all(s["prompt"] and s["name"] for s in SCENARIOS))

    def test_links_reference_lists_each_path_and_no_site_address(self):
        for path in PATHS:
            self.assertIn(f"`{path}`", LINKS)
        self.assertNotIn("://", LINKS)

    def test_skill_links_the_reference(self):
        self.assertIn("(references/links.md)", TEXT)

    def test_link_scenarios_carry_the_current_reference(self):
        # A fixture run has no tools, so the scenario stands in for reading the reference file.
        self.assertGreaterEqual(len(LINK_SCENARIOS), 2)
        for scenario in LINK_SCENARIOS:
            self.assertEqual(scenario["links_reference"], LINKS)


if __name__ == "__main__":
    unittest.main()
