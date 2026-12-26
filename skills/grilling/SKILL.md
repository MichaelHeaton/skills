---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, asks for a gap analysis of a plan or design, when an agent-ready ticket still has open design branches, or when any grill trigger phrase appears.
---

# Grilling

Interview the user about their plan until no decision in it is left open or silently assumed. You are done when they
confirm that you both mean the same thing. Build nothing before that.

## Each turn

Ask **one question**, then stop. Pick a decision that depends on nothing still open, the one that shapes most of what
follows.

- **Buttons.** When you have a tool that shows a question with choices (such as `AskUserQuestion`), ask with it: two
  choices, up to four when they really differ, your recommendation first, and always room for the user's own answer.
- **Short.** Give only the facts this answer needs, in under 100 words. The rest goes in the record.
- **Numbered** through the whole session, buttons included, because the user refers back by number. A question asked
  again keeps its number.
- **"Yes" accepts** your recommendation, and so does "you pick".

Without a button tool, use this form:

```text
❓ **Q<n>** - **<title>**: <question>

➡️ <your recommended answer, and why in one line>
```

An answer often settles more than you asked. Take every decision in it, and don't ask about those again.

## Facts are your job

Decisions are the user's. Anything you can look up, you look up. Send a slow search to a subagent and ask about something
that doesn't depend on it. When a result comes back while a question is waiting, keep it for the next turn.

## Before you accept an answer

Search the tickets, decision records and design docs for an earlier decision on the same thing, or one that was tried and
reversed. If one disagrees, that is your next question: show its date, its reason and where it is recorded, and ask which
stands. If none does, move on without mentioning the search.

## Keep the record

A long session outlives your memory of it. As each answer lands, write down the decision with its number and reason, and
what is still open: in the design doc or file the session is about, or in the chat when there is none. In a repository, use
the `domain-modeling` skill as well, so a settled term reaches the glossary in the same turn.

When the session is tied to a ticket, ground the questions in its acceptance criteria and scope. Say what should change on
it before you change it.
