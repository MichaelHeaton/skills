---
name: implement
description: Implement work from a spec or Iris ticket with TDD at seams and a closing code-review. User-invoked only.
disable-model-invocation: true
---

Implement the work described by the user in the spec or ticket.

If the user passes a ticket reference (Iris key such as `ABC-123`, or another format documented in `docs/agents/issue-tracker.md`), fetch it from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

If `docs/agents/issue-tracker.md` is missing, tell the user to run `/setup-matt-pocock-skills` once.

Write the test first as in the coder role's TDD reference (`roles/coder-reference/tdd.md`), where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, call the Skill tool with `code-review` to review the work.

Commit your work to the current branch.

## Who invokes this skill

This skill is **human-only** (`disable-model-invocation: true`). Coordinator-started agents implement from the ticket body directly, write the test first as in the coder role's TDD reference, and run `code-review` **in one context** (not parallel sub-agents) without loading this wrapper.
