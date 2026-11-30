"""The glossary's checkable rules (docs/glossary-format.md): entry layout, bold terms and no ticket references.
Run: python3 -m unittest scripts.tests.test_glossary -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY = ROOT / "GLOSSARY.md"
FORMAT = ROOT / "docs" / "glossary-format.md"
ENTRY = re.compile(r"^\*\*(?P<term>[^*]+)\*\*: \S")
OPTIONAL = ["Also known as", "Related, not the same", "Formerly"]
TICKET = re.compile(r"\b(LAB|NEXUS|PRJ|OPS|IRIS)-\d+\b")


def entries(text):
    """Yield (term, lines) for each entry in the Terms section."""
    term, lines = None, []
    for line in text.split("## Terms", 1)[1].splitlines():
        m = ENTRY.match(line)
        if m:
            if term:
                yield term, lines
            term, lines = m.group("term"), []
        elif term and line.startswith("- "):
            lines.append(line[2:])
    if term:
        yield term, lines


def names(term):
    """An entry answers to its term and to an acronym in brackets: 'Model Context Protocol (MCP)'."""
    found = {term.lower()}
    m = re.match(r"(.+?) \((\w+)\)$", term)
    if m:
        found |= {m.group(1).lower(), m.group(2).lower()}
    return found


def label(line):
    return line.split(":", 1)[0]


class GlossaryLayout(unittest.TestCase):
    def setUp(self):
        self.text = GLOSSARY.read_text()
        self.entries = list(entries(self.text))

    def test_has_entries(self):
        self.assertGreater(len(self.entries), 0)

    def test_source_then_senses_then_scope_note(self):
        for term, lines in self.entries:
            labels = [label(l) for l in lines]
            self.assertEqual(labels[0], "Source", f"{term}: first line must be Source")
            rest = labels[1:]
            while rest and rest[0].startswith("Sense "):
                rest = rest[1:]
            self.assertTrue(rest and rest[0] == "Scope note", f"{term}: Scope note must follow Source (and any Sense lines)")
            optional = rest[1:]
            for name in optional:
                self.assertIn(name, OPTIONAL, f"{term}: unknown line '{name}'")
            self.assertEqual(optional, sorted(optional, key=OPTIONAL.index), f"{term}: optional lines out of order")

    def test_every_bold_term_has_an_entry(self):
        known = set()
        for term, _ in self.entries:
            known |= names(term)
        for term, lines in self.entries:
            for line in lines:
                for bold in re.findall(r"\*\*([^*]+)\*\*", line):
                    self.assertIn(bold.lower(), known, f"{term}: bold '{bold}' has no entry")

    def test_no_ticket_references(self):
        for path in (GLOSSARY, FORMAT):
            self.assertIsNone(TICKET.search(path.read_text()), f"{path.relative_to(ROOT)} cites a ticket")


class Helpers(unittest.TestCase):
    def test_acronym_names(self):
        self.assertEqual(names("Model Context Protocol (MCP)"), {"model context protocol (mcp)", "model context protocol", "mcp"})


if __name__ == "__main__":
    unittest.main()
