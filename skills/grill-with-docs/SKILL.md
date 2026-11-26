---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design while creating or updating glossary entries and ADRs as decisions land. User-invoked only.
disable-model-invocation: true
---

# Grill with docs

Run a grilling session that also maintains domain language on disk: glossary terms and ADRs when the three ADR gates in `domain-modeling` are met. Use when the outcome should survive the chat (repo docs, not just thread consensus).

Call the Skill tool twice: first with `grilling`, then with `domain-modeling`. Keep both active for the whole session — each settled term or qualifying decision should flow through `domain-modeling` in the same turn, not batched at the end.

Do not call another user-invoked skill from here. Do not link to `domain-modeling` in markdown as a substitute for invoking it with the Skill tool.

## Coordinator vs human at the desk

**Coordinator-started run**: typical when an Iris ticket needs design hardening before groomed → in_progress, or when a Cloud Agent is shaping `MichaelHeaton/skills` (or another repo) and should leave `GLOSSARY.md` / `docs/adr/` or `docs/design/` artifacts. Publish rounds where Michael can see them; pause for answers when frontier questions need a human. If the run cannot wait, one round plus a clear wait beats silent assumptions.

**Human-invoked**: same pairing of skills; the human answers in chat and approves file writes as terms and ADRs are offered.

When grilling settles scope that belongs on the ticket, say what should change on the Iris ticket before moving status.