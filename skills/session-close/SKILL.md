---
name: session-close
description: Wraps up a chat so it can be closed or archived with nothing lost. Use when the user says close session, close out, wrap up, archive this chat, done for the day, or asks whether a chat is safe to close; also use when starting work from an old close-out note. For where a chat stands while it carries on, use check-in.
---

# Session close

The user wants this chat gone, often because too many are open. Leave everything that matters where the next chat will
find it, then say whether it is safe to close.

The rule for each thing below: if it exists only in this chat, on this machine or in your memory of the conversation, it
is not saved yet.

## Save what exists only here

1. **Take stock.** Look back over the whole chat and read every ticket and pull request live, as the `check-in` skill
   says.
2. **The work.** Commit and push what this chat changed, the way each repository does it. A branch worth keeping gets a
   pull request, and each open pull request is on its way to merge and linked on its ticket. Closing is no reason to
   merge early, skip a review or discard a change. Leave alone what another session or the user changed. If the user's
   rules ask for a yes before a push or a pull request, ask for all of them in one question.
3. **The tickets.** Set each one to its true state, and close it when its work is finished. A leftover, a step only a
   person can do or a question still open becomes a ticket, or a comment on the one it belongs to, so it does not hold
   the chat open.
4. **What was learned.** Save to memory only what later chats need and no ticket, repository or document holds: a
   preference, a correction, a decision and its reason.
5. **What is running.** Stop the background jobs this chat started. Remove its worktrees once their work is pushed,
   never by force.

## Leave one close-out comment

Put it on the ticket this chat worked on. When there were several, use the main one, and give each of the others its own
next step. With no ticket, offer to file one; a file on this machine is not a record.

```text
Close-out
Done: <what is finished, with links>
Tried and failed: <what, and why it failed>
Open: <what is left, and what each waits on>
Not saved: <repository, branch and files, and why>
Next step: <the first thing to do, exact enough to start cold>
```

Leave out a line with nothing to say. A secret seen in the chat never goes in: name where it is kept.

## Give the verdict

The first line of your answer is `Safe to close.` or `Not yet: <what would be lost>`. Work that carries on elsewhere,
such as a pull request its own pipeline will merge, does not hold the chat open. Then say in a few lines what was saved
and where the work picks up. Ask only what you need to turn `Not yet` into `Safe to close`, one question at a time.
Archive the chat only when the user says so.

## Picking up from an old close-out

It was true when it was written. Read the tickets, pull requests and branches it names before you act on it, and go by
what you find. Don't try again what it says failed, unless the reason it failed is gone.
