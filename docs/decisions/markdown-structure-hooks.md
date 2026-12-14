# Markdown structure hooks

Three pre-commit hooks for Markdown slips the reviewer kept finding. Code:
[comment_lint/mdstructure.py](../../comment_lint/mdstructure.py). Tests:
[tests/test_md_structure.py](../../tests/test_md_structure.py).

## Why

In the LAB-2611 retro the same Markdown slips came back as Nits, each costing a coder round: a change-log bullet out
of date order or inserted mid-list, a blank line splitting a tight list, a numbered item landing outside its list, and
a new runbook that skipped the template headings. A script can decide each of those from the file alone.

## The hooks

- `changelog-date-order` reads `.md` files. Under a heading whose text is `Change log` or `Changelog` (any case, up to
  the next heading of any level), it reads the top-level `-`, `*` or `+` bullets that start with a date: `2026-12-13`,
  `13 Dec 2026` or `Dec 13, 2026`, optionally inside `**`, backticks, `[` or `(`. Most entries set the order: if more
  neighbouring pairs rise than fall the section is oldest first, otherwise newest first. A bullet that breaks that order
  is reported at its line. Equal dates pass.
- `markdown-list-structure` reads `.md` files and reports two things. A list whose item gaps are only partly blank is
  reported at each item that follows a blank line; a list with a blank line between every item, or whose items hold
  several blocks, is a loose list and passes. An ordered list must start at 0 or 1 and count up by one, or repeat its
  first number (`1.` on every item); a number that skips or restarts, or a list that starts at 2 or more because a
  paragraph split it off, is reported at that item.
- `runbook-template-headings` reads files under `docs/runbooks/` <!-- doc-refs: ignore --> (override `files` for another folder). It finds the
  nearest `TEMPLATE.md` in the file's folder or above, and fails each template heading the runbook lacks at the same
  level and text, ignoring case and emphasis. Template headings with a `<placeholder>` or `{placeholder}` are not
  required, so a title line such as `# <Runbook title>` is free. With no `TEMPLATE.md`, nothing is checked.

`<!-- md-structure: ignore -->` on a line, or the line above, silences the first two hooks for that line. Fenced
code is never read.

## Why custom code for lists

The ticket asked for markdownlint rules where they cover this. They do not cover it enough: markdownlint's `MD029`
checks the numbering of an ordered list, but no rule flags a blank line splitting a tight list, and running it means
adding Node to every consumer's pre-commit environment for one rule. The checks here are small, and share the fence and
ignore handling with the other two hooks. A repo that already runs markdownlint can keep `MD029` too.

## Stays reviewer judgement

- Where a new subsection heading goes, and whether it swallows content the section already had (the LAB-2166 case): no
  rule decides it, because a heading is valid wherever it is put.
- Whether a change-log entry is worth writing, and whether its date is the right one. The hook checks only the order
  of the dates it finds.
- Whether a runbook's content under each template heading is any good. The hook checks that the headings exist.
- Whether a loose list should have been tight, or the reverse, when every gap is blank.

## Limits

A change-log section with two dated bullets cannot tell which end is new, so a swap there passes. Only bullets directly
under the Change log heading count: dated bullets under a sub-heading are checked as their own section only if that
sub-heading is itself called Change log. A list with two items and one blank gap is uniformly loose, so it passes. A
list item's continuation is judged by indent alone, with a tab counting as four spaces.

## In this repo

`tests/test_md_structure.py` runs the hooks on this repo's own Markdown, except the vendored `skills/retro` and the
files `SELF_EXCLUDE` in `tests/test_doc_refs.py` names. `docs/design/agent-factory.md` marks its numbered decisions,
which continue across a heading, with the ignore comment.
