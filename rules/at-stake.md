---
name: at-stake
description: The At stake part of a code or bug ticket, its four conditions and its exact format.
source: new
---

# at-stake

## Rule

A code or bug ticket's description says what the owner's OK on the ticket covers, so that it can count for the pull
request too. Write it for the person who approves: what could go wrong, not how the code works.

### Conditions

1. `access`: changes who can do what, sign-in or secrets.
2. `data`: puts real data at risk.
3. `merge`: changes what the train may merge.
4. `revert`: can't be undone by a revert.

### Format

One part under the heading `## At stake`, with one line per condition that applies:

```
## At stake
- 1 access: an agent with the role can rename labels. Paths: services/tickets/internal/access/
```

A line is `- <number> <name>: <words> Paths: <path>, <path>`, with the number and name from the list above and no
backticks. The paths are as narrow as the ticket allows: the pull request stays under them.

When no condition applies:

```
## At stake
none
```

`none` is a claim, not an OK: the script and the reviewer still look for the four conditions on the pull request.

## Checked by

`python3 -m unittest scripts.tests.test_groom_check`: `scripts/groom_check.py` checks the format. Nothing checks that
the words are true.
