# Kill switch

## Decision

The switch that stops agents is one ticket's label named `coordinator-paused`. An agent reads that ticket's labels at the start of a run and again before it opens or updates a pull request. If the label is set, it leaves one comment on its own ticket, leaves no half-done state, and stops. If the labels cannot be read, the switch counts as on and the agent stops the same way. The agent finds the kill-switch ticket in its routine prompt, so the identifier lives only in the routine prompts and the scripts that read it.

## Why

The owner needs to stop all new agent work in one step, from one place. A switch that fails open when it cannot be read would let agents keep working exactly when something is wrong, so the safe reading of "unknown" is "paused".

## What enforces it

Rule 2 of [coordinator-agent-rules](../../rules/coordinator-agent-rules.md) states it. The dispatcher and the routine prompts read this label before they start a run. The headless runner (`scripts/run-headless-role.sh`, its `PAUSE_CHECK_CMD`) has not moved yet and still reads the previous switch ticket, so until it does, pausing it needs the old label as well.
