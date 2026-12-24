"""The glossary's checkable rules (skills/domain-modeling/GLOSSARY-FORMAT.md): order, entry layout, links, and no ticket references, dates or URLs.
Run: python3 -m unittest scripts.tests.test_glossary -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY = ROOT / "GLOSSARY.md"
FORMAT = ROOT / "skills" / "domain-modeling" / "GLOSSARY-FORMAT.md"
SKILLS_USING_TERMS = ("domain-modeling", "codebase-design")
HEADING = re.compile(r"^### (?P<term>.+)$")
LINK = re.compile(r"\[(?P<text>[^\]]+)\]\(#(?P<anchor>[^)]+)\)")
OPTIONAL = ["Also known as", "Related, not the same", "Formerly"]
TICKET = re.compile(r"\b(LAB|NEXUS|PRJ|OPS|IRIS)-\d+\b")
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b"
DAY = r"\d{1,2}(?:st|nd|rd|th)?\b"
SETUP_FACT = re.compile(rf"\b(?:19|20)\d\d\b|\b{DAY} (?:of )?{MONTH}|\b{MONTH} {DAY}|https?://|\bwww\.")


def entries(text):
    """Yield (term, definition, lines) for each entry in the Terms section."""
    term, definition, lines = None, None, []
    for line in text.split("## Terms", 1)[1].splitlines():
        m = HEADING.match(line)
        if m:
            if term:
                yield term, definition, lines
            term, definition, lines = m.group("term"), None, []
        elif term and line.startswith("- "):
            lines.append(line[2:])
        elif term and line.strip() and definition is None and not lines:
            definition = line
    if term:
        yield term, definition, lines


def meaning_lines(text):
    term = None
    for line in text.split("## Terms", 1)[1].splitlines():
        m = HEADING.match(line)
        if m:
            term = m.group("term")
        elif term and (not line.startswith("- ") or line.startswith(("- Sense ", "- Scope note:"))):
            yield term, line


def anchor(heading):
    """The anchor GitHub gives a heading: lower case, punctuation dropped, spaces as hyphens."""
    return re.sub(r"[^a-z0-9 _-]", "", heading.lower()).replace(" ", "-")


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

    def test_alphabetical(self):
        terms = [term for term, _, _ in self.entries]
        self.assertEqual(terms, sorted(terms, key=str.lower), "entries are out of alphabetical order")

    def test_definition_after_heading(self):
        for term, definition, _ in self.entries:
            self.assertTrue(definition, f"{term}: no definition under the heading")

    def test_source_then_senses_then_scope_note(self):
        for term, _, lines in self.entries:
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

    def test_every_link_points_to_an_entry(self):
        targets = {anchor(term): term for term, _, _ in self.entries}
        for term, definition, lines in self.entries:
            for line in [definition, *lines]:
                for m in LINK.finditer(line):
                    target = targets.get(m.group("anchor"))
                    self.assertIsNotNone(target, f"{term}: link #{m.group('anchor')} has no entry")
                    self.assertIn(m.group("text").lower(), names(target), f"{term}: link text '{m.group('text')}' doesn't name {target}")

    def test_no_bold_cross_references(self):
        for term, definition, lines in self.entries:
            for line in [definition, *lines]:
                self.assertNotIn("**", line, f"{term}: use a link, not bold, to mention another entry")

    def test_skills_do_not_avoid_a_glossary_term(self):
        terms = set().union(*(names(term) for term, _, _ in self.entries))
        for skill in SKILLS_USING_TERMS:
            for path in (ROOT / "skills" / skill).rglob("*.md"):
                for line in path.read_text().splitlines():
                    if "_Avoid_:" not in line:
                        continue
                    avoided = re.sub(r"\([^)]*\)", "", line.split("_Avoid_:", 1)[1]).rstrip(". ").split(",")
                    for word in avoided:
                        self.assertNotIn(word.strip().lower(), terms, f"{path.relative_to(ROOT)} avoids a glossary term")

    def test_no_ticket_references(self):
        for path in (GLOSSARY, FORMAT):
            self.assertIsNone(TICKET.search(path.read_text()), f"{path.relative_to(ROOT)} cites a ticket")

    def test_no_dates_or_urls_in_meanings(self):
        for term, line in meaning_lines(self.text):
            found = SETUP_FACT.search(line)
            self.assertIsNone(found, f"{term}: '{found and found.group()}' is a setup fact, not part of a meaning")


class Helpers(unittest.TestCase):
    def test_setup_facts(self):
        for text in ("as of 6 Dec 2026", "since December 6", "on 2026-12-06", "see https://example.com/x", "www.example.com",
                     "as of December 6th", "6th December", "the 1st of May", "Sept 22nd", "3 Jan"):
            self.assertRegex(text, SETUP_FACT)
        for text in ("a job that may 2x its runner, per [runner](#runner)", "5 Markdown files", "Markdown 3", "Decision 5", "2 Marketplace plugins"):
            self.assertNotRegex(text, SETUP_FACT)

    def test_meaning_lines_skip_citations(self):
        text = "## Terms\n### A\ndef\n- Source: a, 2019\n- Scope note: s\n- Related, not the same: r\nstray\n"
        self.assertEqual([line for _, line in meaning_lines(text) if line], ["def", "- Scope note: s", "stray"])

    def test_acronym_names(self):
        self.assertEqual(names("Model Context Protocol (MCP)"), {"model context protocol (mcp)", "model context protocol", "mcp"})

    def test_anchor(self):
        self.assertEqual(anchor("Model Context Protocol (MCP)"), "model-context-protocol-mcp")
        self.assertEqual(anchor("platform-bootstrap"), "platform-bootstrap")


if __name__ == "__main__":
    unittest.main()
