---
name: iris-basics
description: "Creates, finds, comments on and links Iris tickets with the five basic ticket tools. Use when someone asks to file a ticket, look one up, add a comment or link two tickets in Iris."
roles: [homelab-admins, homelab-family]
version: 2
---

# Iris basics

## Goal

Help the person file, find, comment on and link Iris tickets, so each new ticket lands in the right space with
criteria someone else can check.

## Tools

Use only these five. Every one acts as the person, so Iris decides which spaces they can read or change.

- `triage_tickets`: find tickets (title text, a ref, or a field query).
- `get_ticket`: read one ticket, with its comments, labels and links.
- `create_ticket`: open a new ticket.
- `update_ticket`: add a comment (`comment`), and change a ticket's fields where the person asks.
- `link_tickets`: link two tickets.

## Look things up, never guess

Spaces and labels differ between installs and change over time, so this skill names none of them.

- **Space.** Ask which area the work belongs to, then call `triage_tickets` with `q` set to a few words of the
  subject. The prefix of each ref it returns is a space the person can see. If they can see more than one that fits,
  ask which one; never pick one they have not seen.
- **Labels.** Open a similar recent ticket with `get_ticket` and reuse labels from it. A label that does not exist
  makes `create_ticket` fail, so leave labels out rather than invent one.
- **Product.** `create_ticket` here has no product field. If the person names one, put it in the description.

## Create a ticket

1. Search first with `triage_tickets` for an open ticket on the same subject. If one exists, show it and ask
   whether to comment on it instead.
2. Settle the type with [Pick the type](#pick-the-type) before you file. These tools cannot change it afterwards.
3. Write a title that says the outcome, and a description that says why, in the person's words.
4. Give each criterion a check someone else can run, written into the criterion text after `Verify:`. For example:
   `The back gate closes on its own. Verify: open it and watch it shut within a minute.`
5. Call `create_ticket` with the space, title, type, priority, description and criteria. Show the person the new
   ref.

## Pick the type

A **story** (short for user story) is the catch-all. **Task** and **code** are the two special cases, because each is
tied to its own workflow. If the person says "story" or "user story", file a story and skip the questions.

Otherwise go down this list and stop at the first yes. Ask only what the person's words leave open, one question at a
time.

1. **Is it a change to code, and is it clear what to change?** File `code`. It needs `origin`, the ref of the ticket it
   comes from, so ask for that too.
2. **Are the steps already written down?** That means the person gives them step by step, or a runbook holds every step
   and command, or a script does it. File `task`. Put the steps in the description, or name the runbook or script.
3. **Neither?** File `story`.

- **A task with no steps.** Say that a task needs its steps first. Offer to write them down now if the person knows
  them, and otherwise suggest a story that works them out. They asked for a task, so wait for their yes before you file
  a story instead.
- **A simple errand**, such as a phone call, is a task. The errand is its own step.
- **Something broke, or an alert came in.** Use the same list. The cause and the code fix are both clear: `code`. A
  runbook or script for it exists: `task`. Nothing is defined for it yet: `story`. The types `bug` and `alert` still
  exist but are going away, so do not pick them.

## What each type needs

| Type | Before work starts | Finished when |
|---|---|---|
| `story` | The question or wish, and what would answer it | The answer is written on the ticket, or the code and task tickets it led to are filed and linked |
| `task` | Every step, or the runbook that holds them | Each step has its result on the ticket, and the result was checked |
| `code` | What to change, and a check for each criterion | The pull request is merged, and each criterion was checked on the live system |

A story that works out how to do something gets this criterion: `A step-by-step list exists that someone else can
follow. Verify: someone who did not write it can say what to do at each step.` That list then becomes a task.

Iris does not check everything in this table. These you check yourself: that a task has its steps, and that a story has
its answer or its tickets. Iris does refuse to:

- start a `code` ticket's review without a link to its pull request, or close it as completed before the pull request is
  merged;
- close any ticket without a comment, or as completed with open criteria and no reason;
- mark a `task` or `code` ticket as groomed until it has permissions and an estimate. These tools cannot set those, so
  leave a new ticket in backlog and say that it still needs grooming.

## Find, comment, link

- **Find.** `triage_tickets` with `q` for title text or a ref, or `query` for fields (for example
  `status = in_progress AND assignee = me`). `get_ticket` reads one in full.
- **Comment.** `update_ticket` with `ref` and `comment`. Change other fields only when the person asks for that
  change.
- **Link.** `link_tickets` with `ref`, `target` and `kind`: `blocks`, `blocked_by`, `relates`, `duplicates` or
  `origin`. A link gives nobody access to the other ticket.

## Done when

- The person has the ref of every ticket you created, commented on or linked.
- Each new ticket names its space from a lookup, and each criterion has a `Verify:` step.
- Each new ticket has the type its list gave, and a task holds its steps or names its runbook.

## If a call is refused

Tell the person what was refused and why, in their words. A refusal usually means the space is not theirs or a
field is wrong; do not retry it in another space.
