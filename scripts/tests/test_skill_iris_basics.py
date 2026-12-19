"""The iris-basics skill: roles for admins and family, a version, only the five basic ticket tools, nothing install-specific.
Run: python3 -m unittest scripts.tests.test_skill_iris_basics -v
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "skills" / "iris-basics" / "SKILL.md").read_text(encoding="utf-8")
HEAD, BODY = RAW.split("\n---\n", 1)
SCENARIOS = json.loads((ROOT / "evals" / "iris-basics" / "scenarios.json").read_text(encoding="utf-8"))
# The ticket tools every group in `roles` may call on the gateway path (homelab-infra docs/runbooks/agentgateway.md,
# the homelab-family rule). A tool outside this set would fail for the family group.
BASIC_TOOLS = {"create_ticket", "get_ticket", "triage_tickets", "update_ticket", "link_tickets"}
QUERY_WORDS = {"AND", "OR", "NOT", "IN", "IS"}


class IrisBasicsSkill(unittest.TestCase):
    def test_roles_are_admins_and_family(self):
        self.assertIn("roles: [homelab-admins, homelab-family]", HEAD.splitlines())

    def test_has_a_version(self):
        self.assertRegex(HEAD, r"(?m)^version: [1-9][0-9]*$")

    def test_description_fits_the_gateway_cap(self):
        line = next(l for l in HEAD.splitlines() if l.startswith("description:"))
        self.assertLessEqual(len(line.split(":", 1)[1].strip().strip('"')), 300)

    def test_names_only_the_five_basic_tools(self):
        named = set(re.findall(r"`([a-z]+_[a-z_]+)`", BODY))
        tools = {n for n in named if n.endswith(("_ticket", "_tickets", "_effort", "_file", "_person", "_lease"))}
        self.assertEqual(tools, BASIC_TOOLS)

    def test_no_space_keys_or_ids(self):
        caps = set(re.findall(r"\b[A-Z]{2,}\b", BODY)) - QUERY_WORDS
        self.assertEqual(caps, set(), "an upper-case word may be a space key")
        self.assertNotRegex(BODY, r"\b[A-Z][A-Z0-9]+-[0-9]+\b")
        self.assertNotRegex(BODY, r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

    def test_scenarios_have_expectations(self):
        self.assertTrue(SCENARIOS)
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario["name"]):
                self.assertTrue(any(k.startswith("expect_") and not k.endswith("_lacks") for k in scenario))


if __name__ == "__main__":
    unittest.main()
