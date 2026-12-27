# Review findings need checks

## Decision

When a review finding on an agent pull request is fixed, the fix comes with a check: a test that fails on the old code and passes on the new. If no check fits, the agent records why in a written judgement instead. One pull request gets at most three rounds of fixes, and the ticket comment ends with a tally of the findings and how each was handled. The coder carries these steps, because it fixes review findings on its own pull requests.

## Why

A fix without a check lets the same finding come back, and a reviewer cannot tell a real fix from a plausible one. The round cap stops a loop that is not converging and hands the decision to the owner. The tally shows the owner at a glance how much of a review was acted on.

## What enforces it

`roles/coder-reference/open-pull-request.md` holds the steps. Every coder run that fixes findings reads it.
`scripts/tests/test_roles_review_learning.py` fails when one of them goes, and `evals/coder/routine.json` has a
scenario for each.

Before that, only `roles/coder.md` held them, which the live routine does not read. In fixture runs without them,
Sonnet 5.6 pushed a fourth round of fixes and left out the tally every time.

## Shared lint rules from repeated findings

Decided by the owner on 12 Dec 2026: the PR reviewer turns a repeated finding that a pre-commit hook could catch into
one shared `Lint rule:` ticket in the skills space, instead of one prevention ticket per repository only.

- **Why.** The same lint-catchable finding kept coming back on pull requests in different repositories, each time as
  its own per-repository prevention ticket, even when a shared hook in `.pre-commit-hooks.yaml` already caught it and
  the repository only needed to run it. A reviewer round spent on something a script can catch is wasted, and a
  per-repository ticket never adds the shared rule. Shared rules are added one at a time, from what the reviewer
  actually finds.
- **How.** For a `linter` finding, or a `coder-hook` finding a pre-commit hook could catch, the reviewer first checks
  whether a shared hook already covers it (then names the hook and notes whether the repository runs it). A cause
  seen on a second pull request, or in a second repository, gets one `Lint rule:` ticket in skills, found before it
  is filed so there is never a duplicate. A check only one repository can run stays a per-repository prevention
  ticket. The reviewer never grooms or approves these tickets; they wait for the owner.

`roles/pr-reviewer-reference/finding-tickets.md` holds the steps, for step 7 of `roles/pr-reviewer.md` and for the
routine, and the role's Access section lists the writes;
`profiles/managed-agents/agents/pr-reviewer.md` says the same.
`scripts/tests/test_roles_review_lint_rules.py` checks that the three agree.
