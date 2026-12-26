---
name: check-in
description: Says where a running chat stands and asks the questions still open. Use when the user asks for a check-in, an update, a recap, where things are, what is left, what they forgot or missed, or whether there are open questions, and the chat carries on afterwards. To close or archive the chat use session-close; to question a plan or design use grilling.
---

# Check-in

The user has lost track of a long chat. In one screen, give them a picture that is true right now, then get the answers
only they can give.

## Look back over the whole chat

Start from the first request, not the last message, and include anything a summary of earlier messages carries. List:

- every piece of work asked for, promised or started, and any later request that changed the direction;
- every ticket, pull request, side session and background job;
- every question you asked that has no answer. In a fast exchange an answer often covers one question of several, or a
  new message arrives instead of an answer. Silence is not a yes.

Drop a question that a later message settled or made pointless.

## Check it live

Read each ticket, pull request and job again now. What you remember is only a list of what to read. For a pull request,
read its state, labels, checks and review before you say what it waits on: one that will merge by itself is not waiting
on the user. Say which reads failed.

Where a ticket of this chat is behind the facts, bring it up to date: a status, a missing link, a comment. Work that has
no ticket and will outlive the chat gets one. Start no other work.

## Report

Lead with one line: is the chat on course for what the user first asked, or where did it leave it? Then, leaving out any
part that is empty:

- **Waiting on you:** each thing only they can do or decide.
- **Moving without you:** each thing in progress, and what it waits on.
- **Not started:** what was asked for and has not begun.
- **Done:** one line, with what changed since they last looked.

Write for someone who has forgotten the details: say what a thing is, then its ref. Stay under 200 words. A long list
becomes a count and the few that matter.

## Ask

Say how many questions are open and ask the first one, the one that holds up the most work, the way the `grilling` skill
asks: one question a turn, with buttons where there is a tool for it, your recommendation first. Go on to the next after
each answer until none is left. With no question open, say so, and name the next step you would take.
