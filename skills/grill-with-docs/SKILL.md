---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design while creating or updating glossary entries and ADRs as decisions land. User-invoked only.
disable-model-invocation: true
---

# Grill with docs

Run a grilling session that also maintains domain language on disk: glossary terms and ADRs when the three ADR gates in `domain-modeling` are met. Use when the outcome should survive the chat (repo docs, not just thread consensus).

Call the Skill tool twice: first with `grilling`, then with `domain-modeling`. Keep both active for the whole session — each settled term or qualifying decision should flow through `domain-modeling` in the same turn, not batched at the end.

Do not call another user-invoked skill from here. Do not link to `domain-modeling` in markdown as a substitute for invoking it with the Skill tool.

## Who invokes this skill

This skill is **human-only** (`disable-model-invocation: true`). Coordinator-started agents must not load this wrapper; they invoke `grilling` and `domain-modeling` directly when design hardening should produce glossary or ADR files.

**Human at the desk**: same pairing of skills via the Skill tool; the human answers in chat and approves file writes as terms and ADRs are offered. Publish **one grilling question per turn** where the decision-maker can see them. If the run cannot wait, one question plus a clear wait beats silent assumptions.

When grilling settles scope that belongs on the ticket, say what should change on the ticket before moving its status.
