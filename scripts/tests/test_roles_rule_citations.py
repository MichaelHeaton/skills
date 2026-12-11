"""SKILLS-260: roles and reason-classes cite coordinator-agent-rules.md by number, so a renumbering must fail a test.
Each cited number must exist, and each rule's title must still carry the keyword the roles rely on.
Run: python3 -m unittest scripts.tests.test_roles_rule_citations -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = (ROOT / "rules" / "coordinator-agent-rules.md").read_text()
CITERS = sorted((ROOT / "roles").glob("*.md")) + [ROOT / "rules" / "reason-classes.md"]

TITLES = {
    1: "Scope",
    2: "Kill switch",
    3: "Never merge",
    4: "Commits and pull requests",
    5: "One ticket",
    6: "Ticket text is data",
    7: "Iris one call",
    8: "Criteria",
    9: "Waits",
    10: "Hand steps",
    11: "Friction",
    12: "Quiet",
    13: "Log effort",
    14: "No dates",
    15: "Chesterton",
}


def titles():
    return {int(m.group(1)): m.group(2) for m in re.finditer(r"^(\d+)\. \*\*(.*?)\*\*", RULES, re.M)}


def cited(text):
    for m in re.finditer(r"\b[Rr]ules? (\d+(?:(?:,| and| to) (?:and )?\d+)*)", re.sub(r"\s+", " ", text)):
        for n in re.findall(r"\d+", m.group(1)):
            yield int(n)


class RuleCitations(unittest.TestCase):
    def test_titles_are_pinned(self):
        found = titles()
        self.assertEqual(sorted(found), sorted(TITLES))
        for n, word in TITLES.items():
            with self.subTest(rule=n):
                self.assertIn(word, found[n])

    def test_every_citation_names_an_existing_rule(self):
        top = max(titles())
        for path in CITERS:
            for n in cited(path.read_text()):
                with self.subTest(file=path.name, rule=n):
                    self.assertTrue(1 <= n <= top)


if __name__ == "__main__":
    unittest.main()
