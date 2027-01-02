# Comment policy

The one statement of which code comments stay. Everything that writes or reviews code reads this file and copies none of
it.

The default is no comment. Agents read a comment as a rule and copy it, so a comment has to carry something the code, its
names and its tests cannot. Names say what, git history says why it changed, and docs and checks hold the rules.

## Keep

- **File header:** a few lines on what the file is for.
- **A non-obvious why, or a fact from outside,** on the exact line it protects: what a vendor, protocol or format forces,
  what breaks if the line changes, a unit or limit, a link to an external spec.
- **Licence and attribution text** that a licence or source requires.
- **A docstring that something outside the repository reads:** a package other repositories import, published generated
  docs, or help text a framework shows at run time, such as an MCP tool's. Any other docstring on a function, class,
  constant or field that only describes it is deleted, in scripts and tests too.

Trim a comment worth keeping of anything on the Delete list.

## Delete

- **Name echoes.** If the name does not say it, rename.
- Comments that narrate the code, section banners included.
- Tracker IDs, dates, and who decided what.
- History and changelog notes.
- "Do not remove", "do not change" and "Criterion N" labels. Find the reason first; if it still holds, make it a test.
- Anything that grants an exception or a workaround. It belongs in the check's own configuration.
- Stale comments: no longer true, or pointing at a doc or rule that does not exist.
- Commented-out code.
- TODOs. Each becomes a ticket.

Delete a comment whose rule a test or check already enforces.

## Move

- A rule, convention or decision wider than its line, or a reason repeated on several lines, goes once into the governing
  doc, or becomes a check. If the doc already says it, delete the comment.
- A comment that explains a surprise in our own code goes away when the code is fixed: rename or reshape it.

Out of scope: generated code, vendored code, and compiler or tool directives.
