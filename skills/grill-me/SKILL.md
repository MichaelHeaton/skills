---
name: grill-me
description: A relentless interview to sharpen a plan or design before implementation. User-invoked only.
disable-model-invocation: true
---

# Grill me

Stress-test a plan, ticket scope, or design decision without creating glossary or ADR files. This skill is the thin orchestrator; the interview discipline lives in the model skill `grilling`.

Call the Skill tool with `grilling`.

Do not call another user-invoked skill from here. Do not reimplement the interview in prose instead of invoking `grilling`.

## Coordinator vs human at the desk

**Coordinator-started run** (Cloud Agent, Project worker, Iris-driven groom/coder chain): the agent loads this skill because the ticket or coordinator asked for a grill pass. Post interview rounds in the run thread or ticket-visible channel. The human (usually Michael) answers when at the desk. If the ticket or run says async, or no answer is available within the run's wait policy, stop after one complete round with an explicit wait on the human — do not assume defaults for unsettled branches.

**Human-invoked** (`/grill-me` in Claude Code, Cursor, or claude.ai): the person in the chat is the decision-maker. Same round format and frontier rules as `grilling`; the agent still resolves facts via tools and subagents without pushing lookup work onto the user.

In both modes, completion means an empty frontier and explicit confirmation of shared understanding before implementation or ticket moves.