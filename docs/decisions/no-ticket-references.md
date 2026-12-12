# No ticket references in this repository

## Decision

Files in this repository do not name tickets. Write the fact or decision the ticket stood for, and where a rule needs its reason, put the decision and the why in a file under `docs/decisions/` and link to that file. Ticket links belong in tickets, pull request descriptions and chat. There is one exception: the identifier of the kill-switch ticket appears inside the routine prompts under `profiles/routines/` and the scripts that run it, because those pass it to a tool at run time. It is a runtime identifier there, not a reference. Everywhere else the text says "the kill-switch ticket" and links [the kill-switch decision](kill-switch.md).

## Why

Tickets live in another system. They can move or go away, and anyone who reuses these files has no access to that system, so a ticket number tells them nothing. The owner chose to keep this repository able to stand on its own.

## What enforces it

`scripts/tests/test_standing_rules.py` fails if any file under `rules/` names a ticket. The PR reviewer's comment check (`skills/comment-check/SKILL.md`) flags ticket references in new text. The `no-tracker-ids-in-comments` pre-commit hook blocks tracker IDs in code and config comments; see [tracker IDs in comments](tracker-ids-in-comments.md).
