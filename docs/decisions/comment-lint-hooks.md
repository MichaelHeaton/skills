# Comment lint hooks

Decided: the parts of the [comment policy](../../skills/comment-check/policy.md) a pattern can catch are pre-commit
hooks in [.pre-commit-hooks.yaml](../../.pre-commit-hooks.yaml), beside `no-tracker-ids-in-comments`
([tracker IDs in comments](tracker-ids-in-comments.md)). Every repo that runs this repo's shared hooks gets them.
The parts that need judgement, such as spotting narration or a hidden workaround, stay with the PR reviewer, which
checks each new or changed comment with the comment-check skill against the same policy.

## Why

- Agents read comments as rules and use them to justify workarounds, so comments cause more trouble than they are
  worth. Code says what it does; git history says why it changed; rules live in governing docs and checks.
- A check catches every repeat; a reviewer finding costs a review round each time. Whatever a regex can catch is a
  hook, so the reviewer spends its rounds on judgement.
- One policy file, read by reference, means the coder that writes comments and the reviewer that checks them never
  work from two copies that drift.

## The hooks

All three are `pygrep` hooks with the same comment-marker rule, file types and `docs/` exclusion as
`no-tracker-ids-in-comments`, and match case-insensitively.

- `no-criterion-labels-in-comments`: "Criterion" or "Criteria" followed by a number. A label pointing at a ticket's
  acceptance criteria means nothing outside the tracker.
- `no-do-not-remove-comments`: "do not remove" or "don't remove" (straight, curly or no apostrophe). The reason it
  must stay belongs in a test or check that fails when it goes.
- `no-dated-decisions-in-comments`: a comment holding both a date (`2026-12-12`, `12 Dec 2026` or `Dec 12, 2026`)
  and a decision word (decided, decision, agreed, chose, chosen, approved). Who decided what, and when, is history:
  git and the tracker hold it, and the decision itself goes to a governing doc.

Known limits: like the tracker-ID hook, they read lines, not syntax, so a comment marker inside a string literal
counts. pygrep matches each line as UTF-8 bytes, so a non-ASCII character such as the curly apostrophe is several
bytes: a regex names it literally (`’`), never as `.`, and the tests match bytes the same way. A date without a
decision word, or a decision word without a date, passes: those need the reviewer. Tests build the flagged phrases at
run time so the test files themselves pass the hooks.

## Releasing

A new hook reaches other repos only through a tag of this repo, and a Renovate bump of `rev` does not add hook ids,
so each repo adds the new ids when it moves to a tag that has them. `tests/test_self_lint.py` applies every hook's
regex to skills itself, so skills stays clean before its own config pins the new tag.
