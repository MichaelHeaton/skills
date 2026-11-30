---
name: comment-check
description: "Sorts the code comments in a diff or a folder into keep, move, delete or fix-the-code, so each comment that stays earns its place. Use when reviewing a PR, or when cleaning up a codebase's comments."
---

# Comment check

Agents read comments as rules. A comment that records a convention or a workaround gets copied by the next agent that opens the file, so the rule spreads and drifts, with no single place to change it. The fewer comments, the less drift. Each one has to earn its place.

## Sort each comment

- **Keep** it when it's about that one line and the code can't say it: why an outside API or library forces this, a licence header, a link to a spec, a unit or limit that isn't obvious, public API docs.
- **Move** it when it states something wider than its line: a convention ("always use X here"), a warning that applies elsewhere ("don't call this from a handler"), a workaround other code will copy. It goes once into the repo's central docs (AGENTS.md or docs/), or better, becomes a check (see the encode-corrections skill).
- **Delete** it when the code already says it, when it narrates the next line, when it cites a ticket or PR (git and the tracker hold the history), or when it no longer matches the code.
- **Fix the code** when the comment explains a surprise in our own code ("this looks wrong, but…"). The surprise is the problem: reshape the code so the comment isn't needed.

Before removing a "do not remove" or "do not change" comment, find out why it's there. If the reason still holds, encode it as a check or test, then delete the comment. If it no longer holds, delete the comment. If you can't find the reason, ask the owner before touching it.

## Output

A table: `file:line`, the comment (shortened), the verdict, and why in a few words. For a move, name where it goes. During the pilot, make no changes until the owner has reviewed the table.

Leave generated and vendored code alone.
