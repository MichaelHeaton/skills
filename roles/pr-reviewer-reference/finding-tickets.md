# Tickets for review findings

Read this when your review has a finding that is new in this round. It is the one copy of these steps, for the
[pr-reviewer routine](../../profiles/routines/pr-reviewer.md) and step 7 of the [role](../pr-reviewer.md). Do it before
you post, so each row can name its ticket. Why it works this way:
[pr-reviewer-routine.md](../../docs/decisions/pr-reviewer-routine.md) and
[review-findings-need-checks.md](../../docs/decisions/review-findings-need-checks.md).

**For every step below:** never read an error as "not found". If a search or the report errors, is missing, or answers
in a way you cannot tell from "no ticket", or you have no tool to create a ticket or add a link, file nothing for that
step and list what is unfiled in the ticket comment. A finding with fix-at `none` gets no class ticket and no prevention
ticket. A finding posted in an earlier round gets nothing new. "The project" is the one
the routine prompt names.

## 1. Count it on its class ticket

Find the open `Review finding class: <class> (<repo>)` ticket only through the `review-finding-classes` report
(`iris_tickets_shared_search_run`), never an ad hoc query. There is never more than one open ticket per class and repo;
if the report returns more, use the oldest and say so in the ticket comment.

- **It exists:** comment `<repo>#<pr> @ <sha>: <one line>` and add a relates link to the pull request's ticket.
- **It does not:** create it with that title, labels `review-finding-class`, `friction` and `code-review`, the project,
  priority low, product where the fix lives (the repository, or skills for `rule`). Then comment and link as above.

If you cannot file, put the unfiled class counts in the ticket comment.

## 2. Give it a prevention ticket

Give every finding new in this round (Nits included) one prevention ticket, unless it is a one-off judgement call no check
could catch (its fix-at is `none`). It names the specific check that would have caught the finding: a test, a lint rule, an
AGENTS.md line, a role-file line or a CI check, and the file or command it would live in. There is one prevention ticket
per cause and repo: two findings share a cause when they have the same class and the same check would catch both.

**Search before filing.** Read the class ticket's links for open prevention tickets, and search open `code-review` tickets
whose title starts `Prevent (<repo>):`. An open ticket that earlier ones for this cause were closed into is the cause's
ticket too: read the class ticket's closed prevention links and follow each one's `duplicate_of` to an open ticket.

- **A known cause gets no new ticket.** Comment `<repo>#<pr> @ <sha>: <path:line> <one line>` on it and add a relates link
  to the pull request's ticket. Its row ends `prevent: <REF> (repeat <N>)`, where N is the number of pull requests the
  ticket now records, this one included.
- **A new cause gets a new ticket**, and its row ends `prevent: <REF> (new)`:
  - title `Prevent (<repo>): <cause>`, labels `friction` and `code-review`, work type `unplanned_work`, the project,
    priority low, product of the repository where the check lives (skills for a role-file line);
  - a description naming the check, where it would live and the finding that showed it (`<repo>#<pr> @ <sha>`,
    `path:line`);
  - a relates link to its class ticket and one to the pull request's ticket;
  - **when its check is code** (a test, a lint rule or pre-commit hook, a coder-hook script or a CI check): type `code`,
    with origin the pull request's ticket (Iris refuses a code ticket without an origin) and criteria each with a verify
    line: the check exists where the description says, and it fails on the finding that showed it;
  - **when its check is a rule or wording only** (an AGENTS.md, REVIEW.md or role-file line): type `task`.

## 3. Ask for a shared lint rule

Only for a new finding whose fix-at is `linter`, or a `coder-hook` finding a pre-commit hook could catch. Take the first
that fits:

1. **Already covered.** A hook in `.pre-commit-hooks.yaml` in the skills clone covers it: write `hook: <hook id>` in its
   row and file no `Lint rule:` ticket. If the pull request's repository has no `.pre-commit-config.yaml` using that hook,
   comment `<repo>#<pr> @ <sha>: <path:line> found by <hook id>; repo not yet on it` on its open `lint-rule` rollout
   ticket (`iris_tickets_list`), or with none, write `repo not on shared lint: <hook id>` in the ticket comment.
2. **Only this repository can run the check** (for example one tied to a generator only it has): the prevention ticket is
   enough, for a repo-local hook.
3. **First sighting:** the prevention ticket is enough. A cause is a repeat when its `Prevent (<repo>): <cause>` ticket
   already carries an earlier pull request, or an open prevention ticket for the same check exists for another repository.
4. **A repeat with a rule ticket.** Search open SKILLS tickets labeled `lint-rule` whose title starts `Lint rule:`. A match
   gets a comment `<repo>#<pr> @ <sha>: <path:line>` and relates links to the pull request's ticket and the prevention
   ticket.
5. **A repeat with none.** Create one in SKILLS: type `code`, origin the pull request's ticket, title `Lint rule: <cause>`,
   labels `lint-rule`, `code-review` and `friction`, product skills, priority low, the project. Its description has the
   proposed hook (pygrep regex or script, hook id, file types, exclusions), every finding that showed it
   (`<repo>#<pr> @ <sha>`, `path:line`) and the known false-positive risks. Add relates links to the pull request's ticket
   and each prevention ticket, and comment on each prevention ticket naming it. If the create is refused, file nothing more
   for that rule and list the unfiled rule (cause, proposed hook and the refusal) in the ticket comment.

## What you may write

Only on class, prevention and lint-rule tickets: create one; comment on one (or on a repository's open `lint-rule` rollout
ticket); add a relates link between one and the pull request's ticket, between a prevention ticket and its class ticket, or
between a lint-rule ticket and a prevention ticket. Create nothing else. Never groom, fix, approve for the coder, change the
priority of or close any of them: they wait for the owner.
