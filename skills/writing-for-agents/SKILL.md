---
name: writing-for-agents
description: Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
---

# Writing for agents

**Goal:** the agent behaves the same way on every run, from the fewest words. Each line is paid for on every run that
loads it, so a line stays only if behavior would be worse without it.

## What to write

- **What the agent cannot find by looking:** the unwritten convention, the reason behind a choice, the trap no config
  mentions. Commands, folders and versions stay in the repository, where they cannot go stale.
- **The goal, the limits and the reason for each limit.** Number the steps only when their order matters.
- **An end the agent can check** for each step or task: "every changed model is on the list", not "understand the change".
- **The behavior you want.** A ban names the thing you don't want and brings it to mind. Keep a ban for a hard limit, such
  as a secret or a step with no undo, and say what to do instead.
- **Known words.** One word the model already knows, used the same way each time, replaces a sentence of explanation.

A rule that must always hold, and that a script can test, becomes a hook, a lint rule or a CI check. Text only guides.

## Where it goes

- What every run needs stays in the main file. What only some cases need moves to its own file.
- **The line that points to a file decides whether it is read.** Say what is there and when to open it. If agents miss a
  file, fix that line before you copy the content in.
- Each fact lives in one place. Keep a rule, its reason and its exceptions together.

## Skills

- The description is in context on every turn. Say what the skill does, then one trigger for each separate case; synonyms
  are one trigger.
- A skill that only a person starts gets `disable-model-invocation: true`. Agents and other skills can then not reach it.

## Before you finish

Read each line and delete it if it is out of date, says something twice, repeats what the repository shows, or asks for
what the model does anyway. Delete the whole line; don't shorten it. If every line earns its place, change nothing.
