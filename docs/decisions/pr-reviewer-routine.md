# Why the PR reviewer routine prompt says what it says

The reasons behind rules in [the PR reviewer routine](../../profiles/routines/pr-reviewer.md) and in
[finding-tickets.md](../../roles/pr-reviewer-reference/finding-tickets.md). Read the matching entry before you change or
remove one of those rules. "Step" means a step of the prompt.

## How the prompt is laid out

A run reads the whole prompt, so it holds only what every run needs. Filing tickets for findings happens only when a
finding is new, so its steps are in one file, `roles/pr-reviewer-reference/finding-tickets.md`, which the routine and step 7
of the role share. A run does not need the long role file.

## The rules

### Say each thing once (step 5)

Decided by Michael on 26 Dec 2026, after 115 merged pull requests in three repositories were measured. The median
review was 620 words, and a pull request got almost two. One with nothing to fix was 480 words. A finding was often
written three times: in the table, on the code line and under Details, which was a third of the text. Each passing check had
its own line, so one that failed did not stand out. The checks a review does and the verdict rules did not change.

The count of classes that opened the Details went at the same time: each row carries its class and fix-at, and the
ticket comment carries the class tickets.

### Search before filing, and a code check is type `code` (finding-tickets.md)

By 13 Dec 2026 the reviewer had filed 131 open prevention tickets, all `task` and all in backlog. The coder takes only
code and bug tickets, so none of them could be worked, and about 40 were the same few causes filed again for each pull
request (the review retro of 11 to 13 Dec 2026). So a repeat cause gets a comment and a link on its existing ticket, a
check that is code is filed where the coder can take it, and each row's `(new)` or `(repeat <N>)` shows which causes
recur most.

### The three kinds of ticket (finding-tickets.md)

The owner decided on class tickets on 24 Nov 2026, prevention tickets on 29 Nov 2026 and lint-rule tickets on
12 Dec 2026. Iris cannot limit ticket creation to these kinds, so the text does. Why shared lint rules exist:
[review-findings-need-checks.md](review-findings-need-checks.md).

### A ticket closed to the agent (before step 1)

A review without the ticket cannot check its criteria, so the run posts none and fails (SKILLS-567, decided by
Michael on 27 Dec 2026). The incident behind the rule, and why the run posts no pull request comment, are in
[coder-routine.md](coder-routine.md).
