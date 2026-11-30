# Review finding classes

The fixed list the [pr-reviewer](pr-reviewer.md) uses to classify every finding (LAB-1474). One class per finding, and
a fix-at saying where a repeat is best prevented. Counting by class across pull requests shows which problems keep
coming back, so each is fixed where it starts. Changing this list is a reviewed edit; the reviewer never invents a
class (use `other` and say why).

## Classes

- `lint-format`: formatting, import order, unused variables or anything a formatter or linter would flag.
- `missing-test`: behavior that changed or was added with no test, or a test that does not prove the change.
- `doc-drift`: docs, README, runbook or changelog not updated with the change.
- `ticket-mismatch`: an acceptance criterion not met, or work in the diff that the ticket did not ask for.
- `error-handling`: a failure path that is swallowed, unchecked, unretried or leaves bad state.
- `security`: secrets, missing access checks, tenant leaks, unsafe input or deleted history.
- `naming-glossary`: names that break the repository's glossary or naming rules.
- `dead-code`: code, config or files that nothing uses, or leftovers from an earlier approach.
- `wording-style`: wording or messages that are unclear or against the repository's style rules.
- `comment-placement`: a code comment the diff adds or changes that doesn't earn its place: it states a rule wider than its line, cites a ticket, narrates the code or is stale (the `comment-check` skill).
- `other`: anything that fits no class above; say why in the finding.

## Fix-at

Where a repeat is best prevented.

- `linter`: a CI check or linter rule.
- `coder-hook`: lint or tests the coder runs while working.
- `rule`: a line in a role file or AGENTS.md.
- `grooming`: the ticket was unclear.
- `none`: a one-off judgement call; no class ticket is filed.
