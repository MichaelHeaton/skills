# Issue tracker: Iris

Planned program work lives in **Iris** (ticket keys such as `ABC-123`, `XYZ-45`, and a project key such as `PRJ-7`). Groomed agent work is tracked there, not in per-repo GitHub Issues.

Use native skill **`iris-tickets`** whenever you file or edit a ticket so `work_type` is set correctly (`internal_projects` for skills-program work, `unplanned_work` for friction and interrupts).

## Conventions

- **Read a ticket**: use Iris tools when the harness exposes them; otherwise read the ticket the user names in chat (key + acceptance criteria).
- **File or update work**: follow `skills/iris-tickets/SKILL.md` — always set `work_type`; do not use `gh issue create` for planned program work.
- **Specs and acceptance criteria**: live on the Iris ticket body. There is no default `.scratch/<feature>/issues/` tree unless the human explicitly chooses local markdown (see [issue-tracker-local.md](./issue-tracker-local.md)).

## When a skill says "fetch the relevant ticket"

Resolve the ticket key the user gave and read title, description, and acceptance criteria before starting implementation.

## When a skill says "publish to the issue tracker"

Create or update an Iris ticket per `iris-tickets`, not GitHub Issues.

## Blocking and tracer bullets

Pocock `to-tickets` blocking edges are **not** imported in this repo yet. Work single tickets the human unblocks, or document dependencies in the Iris ticket body until an Iris-aware adapter lands.

## Pull requests

Implementation output is a **GitHub PR** on the target repo. Cross-link in the PR body with `Part of ABC-123`. Use `Resolves` only when the ticket owner has approved closure-by-merge for that ticket.

## GitHub Issues (secondary)

Some repos still use GitHub for discussion. GitHub is not the source of truth for groomed LAB work. Template for GitHub-only repos: [issue-tracker-github.md](./issue-tracker-github.md).
