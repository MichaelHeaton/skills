# Review findings need checks

## Decision

When a review finding on an agent pull request is fixed, the fix comes with a check: a test that fails on the old code and passes on the new. If no check fits, the agent records why in a written judgement instead. One pull request gets at most three rounds of fixes, and the ticket comment ends with a tally of the findings and how each was handled. The coder role carries these steps, because the coder fixes review findings on its own pull requests.

## Why

A fix without a check lets the same finding come back, and a reviewer cannot tell a real fix from a plausible one. The round cap stops a loop that is not converging and hands the decision to the owner. The tally shows the owner at a glance how much of a review was acted on.

## What enforces it

`roles/coder.md` holds the steps. The PR reviewer flags a fix with neither a check nor a recorded judgement.
