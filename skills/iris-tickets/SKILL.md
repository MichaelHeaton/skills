---
name: iris-tickets
description: "Files or updates Iris tickets with the right work_type. Use whenever you create, file, triage or edit an Iris ticket, or when work is interrupted by something unplanned or you hit friction and need to record it. Always sets work_type; interrupts and on-the-spot friction are unplanned_work. Also use when giving someone a link to an Iris object (ticket, project, space, contact, wiki page, product or file)."
---

# Iris tickets

The Iris tools say how calls work, and a refused one says what is missing. This is what they omit.

## Work type

Set `work_type` on every ticket you file, and check it on every one you edit, so it says truthfully whether work was
planned. Which came first, the plan or the interruption?

- `unplanned_work`: it got in the way of a plan. That includes friction you hit mid-task, even when you fix it at once.
- `internal_projects`: planned work on our own systems, tools and skills, features included. Urgent work is still planned
  when it was asked for ahead, and so is a request that reaches you mid-task for later.
- `business_projects`: planned work that an outside customer or the business asked for.
- `changes`: a planned, routine change to something that already runs.

## Links

Give a link only when a tool returned it, or when the object's kind has a row in [references/links.md](references/links.md);
read that file first. The kind decides, not how the ref looks. For any other kind, give the ref, say it has no link, and
write no address at all.

## House rules

- **New code/bug tickets** start with `## At stake` if known (`rules/at-stake.md` in the skills repository).
- **Work that turned out not to be needed** closes as `cancelled`, not `completed`. `completed` on code or bug needs a
  merged pull request.
- **A ticket sitting at `pr_open`** may have a pull request that merged. Look at the pull request before you call the work
  unfinished; if it merged, record the merge and move the ticket on.
- **A step only a person can do** gets the label `needs-lan-cli` when it needs a terminal on the home network, or
  `needs-active-session` when the person only has to be in a live session, for example to approve a tool call.
- **A project's tickets** come from a search with `project = PRJ-n`. Reading the project itself returns everything in it.
- **When your changes show under a person's name**, say in the comment which session you are.

## Not covered yet

Prevention answers and recurrence links for unplanned work depend on fields that Iris has not defined yet. This skill says nothing about them until those fields exist.
