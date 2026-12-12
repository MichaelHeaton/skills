# Comment policy

The one statement of which code comments stay. Every agent and skill that writes or reviews code reads this file
by reference and copies none of it, so the policy is changed in one place.

Agents read comments as rules. A comment that records a convention, a decision or a workaround gets copied by the
next agent that opens the file, so the rule spreads and drifts, and it is used to justify more workarounds. Code
should say what it does through its names and structure. Git history carries why it changed. Rules and decisions
live in governing docs and in checks.

## Keep

- What a function, module or API is for, and how to call it: docstrings and public API docs, including what a
  caller must do.
- A fact about the outside world the code can't show: why a vendor, library or protocol forces this line, a link
  to an external spec, a rate limit, a unit or limit that isn't obvious.
- Legally required text: licence headers and attribution.

A comment worth keeping is still trimmed of anything on the Delete list, such as a tracker ID or a "Criterion N"
label.

## Delete

- Tracker IDs, dates, and records of who decided what.
- History and changelog notes: what the code used to do, when it was added, where it moved from.
- Comments that narrate the code or repeat what it already says.
- "Do not remove", "do not change" and "Criterion N" labels. Before deleting one, find out why it is there (git log,
  git blame, the PR or ticket that added it). If the reason still holds, encode it as a test or check first.
- Anything that grants an exception or a workaround: "skip this here", "temporary until", "ignore the check".
  An exception lives in the check's own configuration or the governing doc, with its reason.
- Stale comments: no longer true of the code, pointing at a retired doc, or citing a rule defined nowhere.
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

- Lint, the parts a pattern can catch: the shared pre-commit hooks in the skills repository's
  `.pre-commit-hooks.yaml` flag tracker IDs, "Criterion N" labels, "do not remove" labels, and dates beside a
  decision word, in code and config comments.
- Judgement, the rest (narration, whether a comment grants a workaround, whether a rule belongs in a doc): the
  comment-check skill in this folder, which the PR reviewer runs on every comment a diff adds or changes and the
  coder runs on its own diff before it pushes.

Out of scope: generated code, vendored code, and compiler or tool directives such as `//go:embed`.
