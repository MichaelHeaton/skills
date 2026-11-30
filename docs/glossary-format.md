# How the glossary is written

[GLOSSARY.md](../GLOSSARY.md) narrows industry terms for this work. It doesn't invent new names or redefine standard ones.

## Entry layout

```md
### Term

The standard definition, trimmed.
- Source: where the definition comes from
- Scope note: how the term is narrowed in this work
- Also known as: other names for the same thing
- Related, not the same: nearby terms that get mixed up with it
- Formerly: retired names for it
```

Rules (checked by `scripts/tests/test_glossary.py`):
- Entries are in alphabetical order, ignoring case, so a reader can find a term by scanning.
- Every entry is a heading, followed by a definition, a Source line and a Scope note line, in that order.
- Also known as, Related, not the same and Formerly are optional, in the order shown.
- A cross-reference is a link to the entry's heading, such as `[service](#service)` or `[MCP](#model-context-protocol-mcp)`, not bold. Every link points to an entry, and its text is that entry's term or acronym.
- A term with more than one established meaning gets numbered Sense lines after Source, each saying its context; the scope note says how to tell them apart.

Goals (judgment, not rules):
- Use a standard industry term before making one up. Cite the standard that defines it.
- Keep the definition to the source's meaning; put the narrowing in the scope note.
- When a real word gets confused with a term, give it its own entry and list it under Related, not the same, rather than banning it.
- Use Formerly only for retired names, so old docs can still be searched.
- Before locking a term, check how the repos already use it. File a ticket for each mismatch so it gets fixed, not forgotten.
- Use stable, well-known examples. Avoid examples from your own systems that are about to change.
- Link a mention of another entry where a reader may want to jump to it, especially under Related, not the same.
- Use standard Markdown links, not `[[wikilinks]]`, so links work on GitHub as well as in Obsidian and editors.
- Write the fact itself. Don't cite tickets: readers may not have access to them.
- The layout follows the thesaurus standards ISO 25964 and ANSI/NISO Z39.19 (scope note, related term), and maps to W3C SKOS if a machine-readable copy is needed later.
