---
name: comment-check
description: "Sorts the code comments in a diff or a folder into keep, trim, move, delete or fix-the-code, and reports each change (on the PR for a diff, as tickets for a folder cleanup), so each comment that stays earns its place. Use when reviewing a PR, or when cleaning up a codebase's comments."
---

# Comment check

The policy, what stays, what goes and where it moves, is [policy.md](policy.md) in this folder. Read it first, every
run; this skill is how to apply it, and repeats none of it.

## Sort each comment

Give each comment one or more verdicts, from the policy's sections, for example trim and move:

- **Keep**: it is on the policy's Keep list.
- **Trim**: keep it, minus the parts on the Delete list.
- **Move**: it goes to a governing doc or becomes a check, as the Move section says. Name where.
- **Delete**: it is on the Delete list. When the right doc or rule can be found or written now, fix the reference or
  define the rule centrally first; when that needs a decision, file a ticket (below).
- **Fix the code**: the comment explains a surprise in our own code.

## When it can't be settled here

When a comment needs a decision this check can't make (a reason that can't be found, a decision still pending, a rule nobody wrote down), file a ticket for it. Don't leave the question in a chat or in another ticket's comments. The ticket says what was found, where, and what decision is needed, so that whoever picks it up, a person or an agent, can settle it.

## Output

The check changes no code. It gives a table grouped by pattern, not one row per comment: the pattern, the verdict, the `file:line` list, and why in a few words. For a move, name where it goes. Plain keeps are counted, not listed. What happens next depends on what was checked:

- **A PR diff:** a finding on a comment the PR adds or changes goes on the PR, for its author to fix in that PR. A finding that needs a decision, or is about code outside the diff, is reported as such, so it can become a ticket.
- **A folder (cleanup):** one ticket per table row, in the space of the repo being checked, with the evidence and the tests to run. Search for an existing ticket first (the iris-tickets skill).
