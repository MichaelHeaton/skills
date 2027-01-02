---
name: comment-check
description: "Sorts the code comments in a diff or a folder into keep, trim, move, delete or fix-the-code, and reports each change (on the PR for a diff, as tickets for a folder cleanup), so each comment that stays earns its place. Use when reviewing a PR, or when cleaning up a codebase's comments."
reads: [skills/comment-check/policy.md]
---

# Comment check

**Goal:** each comment that stays says something the code cannot. This check reports; it changes no code.

Read [policy.md](policy.md) first. It decides what stays. Then run the repository's pre-commit hooks, or
`pre-commit try-repo https://github.com/MichaelHeaton/skills --files <files>` where it has none of ours. What a hook flags
is settled, with the hook id as the reason. Judge the rest yourself, because most useless comments pass the hooks.

Give each comment a verdict: **keep**, **trim**, **move** (say where), **delete** or **fix the code**.

## Report

One table, a row per pattern: the pattern, the verdict, each `file:line`, and why in a few words. Count the keeps.

- **A pull request:** a finding on a comment the diff adds or changes goes on the pull request. Report one outside the
  diff separately.
- **A folder:** one ticket per row, in the space of that repository. Search for an open ticket first.
- **A reason nobody can find, or a rule nobody wrote down,** needs a decision. File a ticket that says what was found,
  where, and what to decide.
