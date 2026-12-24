# Adaptation: skills repo vs mattpocock/skills

Upstream `grilling` @ `6f7f7831a625f040a8e06a0e7954826b87ce775a` (`skills/productivity/grilling`) batches **every question on the current frontier into one round**, then waits for answers before the next round.

This copy keeps the design-tree model, frontier recompute, recommended answers, fact-finding via subagents, and explicit wait-for-user discipline, but changes **pacing**: **one numbered question per assistant turn**, then wait. Frontier logic is unchanged; only serialization of questions differs.

## What changed

| Topic | Upstream @ `6f7f783…` | This repo |
| --- | --- | --- |
| Turn shape | Whole frontier in one message (Q1…Qn, then wait) | **One frontier question per turn** (Q1, wait, Q2, …) |
| Multiple frontier nodes | Ask all independent questions in the same round | Pick one; ask the rest on subsequent turns |
| Ticket grounding | Not in upstream body | Neutral **ticketing system** wording |
| Past decisions | Not in upstream body | Checked before an answer settles a branch; a disagreement is put back to the user (source in `provenance.md`) |
| Description | Generic grill triggers | Also **agent-ready tickets** with open design branches |

## What stayed

- Design tree and frontier definition
- Recommended answer per question; "yes" accepts the recommendation
- Facts are the agent's job; decisions are the user's
- Session ends on empty frontier plus explicit shared-understanding confirmation
- Do not act until the user confirms understanding

See also `provenance.md` in this directory for the full attribution record.
