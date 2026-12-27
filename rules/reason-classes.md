---
name: reason-classes
description: The fixed list of reason classes an agent names when it hands a ticket back, and how a hand-back is written.
source: new
---

# reason-classes

## Rule

When an agent cannot groom, start or finish a ticket, it hands the ticket back with exactly one reason class from
the list below and a one-line reason. The list is the Go Tickets spec's starting list (nexus
`docs/design/tickets.md`, section 1.5, signed off by Michael on 9 Dec 2026), word for word, so the roles in this
repository and the Go service use one vocabulary. A role file names a class only as written here, in
backticks after the word class (for example class `needs a decision`). Never invent a class: use `other` and say why.
Changing this list is a reviewed edit made to the spec and here together.

### Classes

- `more than one repo`: the work needs changes in more than one repository; split it into one-repo tickets.
- `missing verify step`: a criterion has no verify line naming the tool, route or runbook and the expected output.
- `needs a hand step`: a step only a person can do is mixed into the ticket; it becomes its own Hand step task.
- `needs a decision`: a person's choice is needed before the work can be groomed, started or finished.
- `needs access`: the agent lacks a grant, connector or repository access the work needs.
- `too big`: the estimate is over the split hint, or the work needs more than one pull request.
- `wrong type`: agent work that is not of type code or bug, or a type that does not fit the work.
- `wrong product`: no product, the wrong product, or a product with no coder task for its repository.
- `blocked outside project`: a blocker outside the ticket's project that the ticket does not list.
- `stale grooming`: the criteria or description no longer match the code, the spec or the linked tickets.
- `review findings`: review findings the agent cannot fix within the ticket.
- `QA gap`: a criterion cannot be verified as written, or QA found it unmet.
- `build failed`: a build, test or check fails and the agent cannot make it pass.
- `deploy failed`: a deploy step failed.
- `validation failed`: a verify step or post-deploy validation failed.
- `other`: anything that fits no class above; the one-line reason says why.

### Handing back

1. Move the ticket back: to backlog for a class the groomer settles (`more than one repo`, `missing verify step`,
   `too big`, `wrong type`, `wrong product`, `stale grooming`, `needs a decision`), otherwise to groomed. A ticket
   that fails grooming goes to backlog whatever the class, because it was never groomed. Iris may refuse a move; then say so in the comment and leave the status.
2. Write one comment: `hand-back: <class>: <one-line reason>`, then the evidence (what was read, what failed).
3. A class that waits on a permission, proof or choice no agent role has (`needs a hand step`, `needs a decision`,
   `needs access`) also files a task (go through [hand-steps](hand-steps.md) first), one per ask, titled `Hand step:
   <what> for <REF>`, or `Hand step: decide <question> for <REF>` for a decision, assigned to the person who holds the right and linked
   as blocking the ticket (`blocks`, with `origin` the ticket). A decision's comment and task carry the question and a
   recommended answer. The fields and the runbook format are the coder role's [Hand
   steps](../roles/coder.md#hand-steps).
   For `needs a hand step`, only a person means no agent role has the permission or the proven tool yet
   ([hand-steps](hand-steps.md)); the task says which is missing.
4. Never a person wait. The Go Tickets spec retires it (sections 1.5 and 3): the blocking task is the record, and
   the `blocks` link keeps the ticket out of agent work until the task is closed. A hand-back from grooming that files
   no task gets the label `groomer-asked` instead, which whoever answers takes off.
5. A run that holds a lease ends it after the comment (`end_lease`, reason `released`).
6. Moving a ticket between projects is a decision: file it as class `needs a decision`, never move it yourself.

### Friction when a class repeats

A class handed back a second time on the same ticket, or on two tickets in the same project, gets a friction note
([coordinator-agent-rules](coordinator-agent-rules.md) rule 11: friction gets its own ticket): comment on the open ticket titled
`Friction: reason class <class> repeats (<project>)` with the two refs, or create it in backlog, type task, linked
`relates` to both tickets. Repeats show where grooming or a role keeps missing something, so it is fixed where it
starts.

## Why

Before this list each role wrote its own words for a refusal, so nothing could be counted, and a stop that needed a
person sat as a person wait the dispatcher could not see past. One list shared with the Go service lets the
hand-backs be counted by class, and a blocking Hand step task makes the person's part a ticket of its own.

## How to check

`python3 -m unittest scripts.tests.test_reason_classes` fails if this list drifts from the spec's, if
`roles/groomer.md`, `roles/coder.md` or `skills/groom/SKILL.md` names a class not on it, or if any of them tells an
agent to set a person wait.
