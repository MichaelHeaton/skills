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
# The ticket tools this skill uses. Every group in `roles` may call them on the gateway path (homelab-infra
# docs/runbooks/agentgateway.md, the homelab-family rule); the family may also call the Home Assistant and skill tools,
# which this skill does not need.
BASIC_TOOLS = {"create_ticket", "get_ticket", "triage_tickets", "update_ticket", "link_tickets"}
# Backticked snake_case words in the body that are field values, not tools.
NON_TOOL_WORDS = {"blocked_by"}
SNAKE = re.compile(r"`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`")
QUERY_WORDS = {"AND", "OR", "NOT", "IN", "IS"}


def unexpected_names(body):
    return set(SNAKE.findall(body)) - BASIC_TOOLS - NON_TOOL_WORDS


class IrisBasicsSkill(unittest.TestCase):
    def test_roles_are_admins_and_family(self):
        self.assertIn("roles: [homelab-admins, homelab-family]", HEAD.splitlines())

    def test_has_a_version(self):
        self.assertRegex(HEAD, r"(?m)^version: [1-9][0-9]*$")

    def test_description_fits_the_gateway_cap(self):
        line = next(l for l in HEAD.splitlines() if l.startswith("description:"))
        self.assertLessEqual(len(line.split(":", 1)[1].strip().strip('"')), 300)

    def test_names_only_the_five_basic_tools(self):
        self.assertEqual(unexpected_names(BODY), set())
        self.assertTrue(BASIC_TOOLS <= set(SNAKE.findall(BODY)))

    def test_an_admin_only_tool_would_fail(self):
        for name in ("update_contact", "ci_error_log", "woodpecker_step_log"):
            with self.subTest(name=name):
                self.assertEqual(unexpected_names(BODY + f"\nUse `{name}`.\n"), {name})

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

    def test_picks_a_type_and_never_a_retiring_one(self):
        self.assertIn("is the catch-all", BODY)
        self.assertIn("The types `bug` and `alert` still exist but are going away, so do not pick them", re.sub(r"\s+", " ", BODY))

    def test_scenarios_cover_each_type_and_a_task_without_steps(self):
        self.assertEqual({s["expect_type"] for s in SCENARIOS if "expect_type" in s}, {"story", "task", "code", "ask_first"})


if __name__ == "__main__":
    unittest.main()
