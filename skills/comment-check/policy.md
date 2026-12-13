# Comment policy

The one statement of which code comments stay. Every agent and skill that writes or reviews code reads this file
by reference and copies none of it, so the policy is changed in one place.

The default is no comment. Code says what it does through its names, types and structure; git history says why it
changed; rules and decisions live in governing docs and checks. Agents read comments as rules, so a comment that
records a convention, a decision or a workaround is copied by the next agent that opens the file, spreads and
drifts. A comment has to carry something the code cannot.

## Sources

The policy follows these, and is stricter than them where they leave room:

- Google Python Style Guide, section 3.8 "Comments and Docstrings":
  <https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings>. Explain the tricky part, never
  describe the code, and assume the reader knows the language better than you.
- Google Go Style Guide and Go Style Decisions, "Commentary":
  <https://google.github.io/styleguide/go/decisions#commentary>. Comments say why, not what; package and file
  comments say what the file is for.
- Robert C. Martin, *Clean Code* (2008), chapter 4 "Comments": a comment makes up for code that failed to express
  itself, so improve the code first. Its good comments are legal text, informative facts, intent, clarification
  of code you cannot change, warnings of consequences and docs on public APIs; TODOs, which it allows, are tickets
  here.

## Keep

Only these three kinds:

- **File header.** A few lines at the top of a file or module saying what it is for: the job of the file, not a
  list of its functions and not its history.
- **A non-obvious why, or an outside-world fact, at the exact line it protects.** Something a careful reader could
  not get from the code, the names or the tests: why a vendor, library, protocol or file format forces this line
  (for example the layout of a git binary patch), what breaks if the line changes (for example the compare-and-swap
  422 that stops a push being dropped), a link to an external spec, a unit, limit or rate that is not obvious. It
  sits on the line it explains, not in a block at the top of a function.
- **Licence and attribution text** that a licence or a source requires.

A comment worth keeping is still trimmed of anything on the Delete list, such as a tracker ID or a "Criterion N"
label.

### Public API docstrings

A docstring or doc comment that only describes a function, class, constant or field is deleted like any other
comment. It stays only where something outside the repository reads it:

- a library or package that other repositories import (it is published, or another repo depends on it by path or
  version);
- a tool generates documentation from it (pydoc, Sphinx, godoc on an exported Go name, JSDoc or TypeDoc, rustdoc)
  and that documentation is published or read by its consumers;
- a framework reads it at run time, such as a CLI or MCP tool's help text or an OpenAPI description.

Scripts, tests, internal modules and anything under `scripts/` or `tests/` are not public API, whatever a linter
default says. A public docstring that stays still says what the name cannot: arguments, returns, errors and what a
caller must do, not the name restated.

## Delete

- **Name echoes**: a comment or docstring that restates what a function, constant, field or block is, when the
  name and signature already say it. If the name does not say it, rename instead of commenting.
- Comments that narrate the code or repeat what it already says, including section banners that name the next
  function.
- Tracker IDs, dates, and records of who decided what.
- History and changelog notes: what the code used to do, when it was added, where it moved from.
- "Do not remove", "do not change" and "Criterion N" labels. Before deleting one, find out why it is there (git log,
  git blame, the PR or ticket that added it). If the reason still holds, encode it as a test or check first.
- Anything that grants an exception or a workaround: "skip this here", "temporary until", "ignore the check".
  An exception lives in the check's own configuration or the governing doc, with its reason.
- Stale comments: no longer true of the code, pointing at a retired doc, or citing a rule defined nowhere.
- Commented-out code: git keeps it.
- TODOs: each becomes a ticket, and the comment goes.

A comment whose rule a test or check already enforces is deleted too. If the test covers less than the comment
claims, widen the test first.

## Move

- A rule, convention or decision, a warning that applies beyond its line, or the same reason repeated on several
  lines, goes once into the repository's governing doc: AGENTS.md, a runbook, a design doc or an ADR. Where it
  matters, it becomes a test or lint check instead (the encode-corrections skill). If the doc already says it,
  delete the comment.
- A comment that explains a surprise in our own code ("this looks wrong, but...") is not moved but removed by
  fixing the code: rename or reshape it so the surprise, and the comment, go away.

## Checked by

- Lint, what a script decides without judgement: the shared pre-commit hooks in the skills repository's
  `.pre-commit-hooks.yaml`. Regex hooks flag tracker IDs, "Criterion N" labels, "do not remove" labels, dates
  beside a decision word, and a TODO or FIXME at the start of a comment. Python hooks flag a whole-line comment
  whose words are only the name on the next code line, and a Python one-line docstring whose words are only its
  function or class name.
- Judgement, the rest: whether a why is really non-obvious, whether a docstring is public API, narration that says
  more than the name, a workaround, a rule that belongs in a doc, commented-out code. The comment-check skill in
  this folder does it; the PR reviewer runs it on every comment a diff adds or changes, and the coder on its own
  diff before it pushes.

Out of scope: generated code, vendored code, and compiler or tool directives such as `//go:embed`.
