---
name: grill-me
description: A relentless interview to sharpen a plan or design before implementation. User-invoked only.
disable-model-invocation: true
---

# Grill me

Stress-test a plan, ticket scope, or design decision without creating glossary or ADR files. This skill is the thin orchestrator; the interview discipline lives in the model skill `grilling`.

Call the Skill tool with `grilling`.

Do not call another user-invoked skill from here. Do not reimplement the interview in prose instead of invoking `grilling`.

## Who invokes this skill

This skill is **human-only** (`disable-model-invocation: true`). Coordinator-started agents must not load this wrapper; when a ticket or run needs a grill pass, they invoke `grilling` directly with the Skill tool.

**Human at the desk** (`/grill-me` in the chat harness): the person in the session is the decision-maker. Invoke `grilling` as above. Post **one question per turn** in the thread; wait for the answer before the next. If the session is async or the human is unavailable within the run's wait policy, stop after one complete question with an explicit wait — do not assume defaults for unsettled branches.

Completion means an empty frontier and explicit confirmation of shared understanding before implementation or ticket updates.
