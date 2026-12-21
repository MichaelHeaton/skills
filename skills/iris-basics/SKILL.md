---
name: iris-basics
description: "Creates, finds, comments on and links Iris tickets with the five basic ticket tools. Use when someone asks to file a ticket, look one up, add a comment or link two tickets in Iris."
roles: [homelab-admins, homelab-family]
version: 1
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
2. Pick the type from what the work is: `task` for a chore or errand, `bug` for something broken, `story` for a
   feature. `code` needs `origin`, the ref of the ticket it comes from.
3. Write a title that says the outcome, and a description that says why, in the person's words.
4. Give each criterion a check someone else can run, written into the criterion text after `Verify:`. For example:
   `The back gate closes on its own. Verify: open it and watch it shut within a minute.`
5. Call `create_ticket` with the space, title, type, priority, description and criteria. Show the person the new
   ref.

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

## If a call is refused

Tell the person what was refused and why, in their words. A refusal usually means the space is not theirs or a
field is wrong; do not retry it in another space.
