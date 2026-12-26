---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, asks for a gap analysis of a plan or design, when an agent-ready ticket still has open design branches, or when any grill trigger phrase appears.
---

# Grilling

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **turns**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask **one frontier question per assistant turn**: number it sequentially across the session and give your recommended answer. Then stop and wait for the user's answer before the next turn.

When several decisions sit on the frontier at once, pick one (for example the highest-leverage branch or the fewest downstream dependents) and ask only that question this turn. Do not batch the whole frontier into one message.

Format each turn like so:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each answer reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the **next single question**. A question whose answer depends on another question still open belongs to a _later_ turn, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, ticket body, another repo, tools), dispatch a subagent with a fresh context window to find it; do not ask the user for anything you could look up yourself. Do not block the interview on a slow lookup: a running exploration is an unsettled prerequisite, so questions downstream of that fact wait until the subagent reports; on a later turn you may ask the user another independent frontier question while exploration runs. The _decisions_ are the user's: put each to them one at a time and wait.

Before you accept an answer that settles a branch, search the tickets, decision records and design docs you can reach for an earlier decision on the same thing, or one that was tried and reversed. If one disagrees with the answer, show it with its date, its reason and where it is recorded, and ask which stands, as this turn's one question; the branch stays open until the user says. If none disagrees, carry on to the next question without mentioning the search.

When the session is tied to a ticket from the ticketing system, ground questions in that ticket's acceptance criteria and scope. If grilling exposes new decisions that belong on the ticket, say so explicitly before acting.

The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Do not act on it until the user confirms you have reached a shared understanding.
