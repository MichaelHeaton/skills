---
name: hand-steps
description: When a step becomes a Hand step ticket, and the line that says which role could do it.
source: new
---

# hand-steps

## Rule

A role and its permissions decide who does a step, not whether the holder is a person or an agent. Ask which role
could do it, and whether that is proven enough.

### First try not to make one

Before filing a Hand step, go through this list and stop at the first that fits:

1. An agent can do it now with a tool or runbook it may use. It does that itself, or files a normal task for the role
   that can.
2. A check that only reads has no runbook yet. File a code ticket for the runbook, not a Hand step.
3. A machine can do it, but it changes something live. The Hand step asks for one OK and names the runbook an agent
   starts afterwards.
4. Nobody else holds the right or can reach it: a new secret, a device, a choice, a permission for an account. This
   stays a full Hand step.

Never a Hand step:

- Starting an Ops Runbook with `mutates: false`. An agent that holds the tool for it starts it. One that doesn't
  leaves a normal task for a role that does.
- Merging a pull request. The pull request is that ask.

### The extra line

The description of every Hand step ticket, a decision included, starts with this line, just under the title:

`Who could do this: <role>. Not yet because: <what is missing or not proven>.`

The other fields and the runbook format are the coder role's [Hand steps](../roles/coder.md#hand-steps).

## Why

Hand step tickets piled up for steps that needed no person: read-only runbooks an agent may start, and tickets saying
an agent couldn't start one when it could. Michael's rule of 26 Dec 2026 is that a role and its permissions decide who
does a step. Naming what is missing shows what to build or prove so the next one needs no Hand step.

## How to check

`python3 -m unittest scripts.tests.test_hand_steps_shared_rule` fails if the line is written in a second place or a
role, rule or template stops pointing here. A reviewer reads a new Hand step ticket for the line.
