# Adaptation: skills repo vs mattpocock/skills

Upstream `grilling` @ `6f7f7831a625f040a8e06a0e7954826b87ce775a` (`skills/productivity/grilling`) batches **every question on the current frontier into one round**, then waits for answers before the next round.

This copy keeps the idea (ask only what depends on nothing open, recommend an answer, look facts up, wait for the user) in shorter words, and changes the **pacing**: **one numbered question per assistant turn**, then wait.

## What changed

| Topic | Upstream @ `6f7f783…` | This repo |
| --- | --- | --- |
| Turn shape | Whole frontier in one message (Q1…Qn, then wait) | **One frontier question per turn** (Q1, wait, Q2, …) |
| Multiple frontier nodes | Ask all independent questions in the same round | Pick one; ask the rest on subsequent turns |
| Ticket grounding | Not in upstream body | Neutral **ticketing system** wording |
| Past decisions | Not in upstream body | Checked before an answer settles a branch; a disagreement is put back to the user (source in `provenance.md`) |
| Buttons | Not in upstream body | Used where the harness has a tool for them |
| Record and glossary | A separate skill, `grill-with-docs` | Part of this skill |
| Description | Generic grill triggers | Also **agent-ready tickets** with open design branches |

## What stayed

- Asking only questions whose prerequisites are settled
- Recommended answer per question; "yes" accepts the recommendation
- Facts are the agent's job; decisions are the user's
- The session ends when nothing is open and the user confirms the shared understanding
- Do not act until the user confirms understanding

See also `provenance.md` in this directory for the full attribution record.
