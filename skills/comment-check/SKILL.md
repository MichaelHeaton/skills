---
name: comment-check
description: "Sorts the code comments in a diff or a folder into keep, trim, move, delete or fix-the-code, and reports each change (on the PR for a diff, as tickets for a folder cleanup), so each comment that stays earns its place. Use when reviewing a PR, or when cleaning up a codebase's comments."
---

# Comment check

Agents read comments as rules. A comment that records a convention or a workaround gets copied by the next agent that opens the file, so the rule spreads and drifts, with no single place to change it. The fewer comments, the less drift. Each one has to earn its place.

## Sort each comment

A comment can get more than one verdict, for example trim and move.

- **Keep** it when it's about that one line and the code can't say it: why an outside API or library forces this, a licence header, a link to a spec, a unit or limit that isn't obvious, public API docs (including what a caller must do).
- **Trim** it when it's worth keeping apart from a ticket ID, a "Criterion N" label or another pointer into the tracker. Git and the tracker hold the history.
- **Move** it when it states something wider than its line: a convention ("always use X here"), a warning that applies elsewhere, a workaround other code will copy, or the same reason repeated on several lines. It goes once into the repo's central docs (AGENTS.md or docs/), or better, becomes a check (see the encode-corrections skill). If the central doc already says it, delete the comment instead, or replace it with a link.
- **Delete** it when the code already says it, when it narrates the next line, or when it's stale: it no longer matches the code, points at a retired doc, or cites a rule defined nowhere. When the right doc or rule can be found or written now, fix the reference, or define the rule centrally, and then trim or delete. When it needs a decision, file a ticket (below).
- **Fix the code** when the comment explains a surprise in our own code ("this looks wrong, but…"), such as a misleading name. The surprise is the problem: reshape the code so the comment isn't needed.

A comment whose rule a test or check already enforces can go. If the test covers less than the comment claims, widen the test first.

Before removing a "do not remove" or "do not change" comment, find out why it's there: git log and git blame, and the PR or ticket that added it. If the reason still holds, encode it as a check or test, then delete the comment. If it no longer holds, delete the comment.

A TODO becomes a ticket, and the comment goes.

## When it can't be settled here

When a comment needs a decision this check can't make (a reason that can't be found, a decision still pending, a rule nobody wrote down), file a ticket for it. Don't leave the question in a chat or in another ticket's comments. The ticket says what was found, where, and what decision is needed, so that whoever picks it up, a person or an agent, can settle it.

## Output

The check changes no code. It gives a table grouped by pattern, not one row per comment: the pattern, the verdict, the `file:line` list, and why in a few words. For a move, name where it goes. Plain keeps are counted, not listed. What happens next depends on what was checked:

- **A PR diff:** a finding on a comment the PR adds or changes goes on the PR, for its author to fix in that PR. A finding that needs a decision, or is about code outside the diff, is reported as such, so it can become a ticket.
- **A folder (cleanup):** one ticket per table row, in the space of the repo being checked, with the evidence and the tests to run. Search for an existing ticket first (the iris-tickets skill).

Leave out generated code, vendored code and compiler directives such as `//go:embed`.
