---
name: encode-corrections
description: "Turns a correction or a repeated agent mistake into something that makes the mistake impossible or caught (a design change, a type, a lint or CI check, a test) instead of more instructions. Use when the owner corrects an agent, when a review finding or mistake shows up a second time, or when a code comment states a rule."
---

# Encode corrections

An instruction is the weakest fix: nothing fails when an agent skips it, and agents are non-deterministic. When a mistake repeats, change the repo so the next agent can't make it, or so a deterministic check catches it.

## When it applies

- The owner corrects an agent in a session.
- A mistake or review finding happens a second time.
- A code comment states a rule ("always do X here", "don't change this"). Agents copy comments as rules and repeat their workarounds, so a comment that applies beyond its own line is a rule in the wrong place. Move it to the repo's central docs (DRY), or better, encode it.

## Fix it at the highest level that works

1. **Design it out.** One owner per piece of state, one supported way per task. Delete the old way an agent would copy.
2. **Types**, so the wrong thing can't be written.
3. **A lint or CI check** whose error message names what to use instead.
4. **A test** of the behavior, not the internals.
5. **Docs last**, only for judgment calls that no check can make.

Say why each higher level didn't work.

## What good looks like

- **Seen to fail.** Run the new check against a real past mistake and keep the failing output.
- **Same everywhere.** The same command runs locally and in CI.
- **No noisy backlog.** When the pattern is already common, fail only on new copies, and remove the old ones as you touch them.
- **Approved.** The owner approves each new check, through the PR review and the owner's merge. An agent adds a check only inside a reviewed PR, never straight to the default branch, so an unattended agent such as the coder adds it in its PR and doesn't stop to ask. Agent-written checks without review turn into slop.
- **One table.** AGENTS.md keeps a short table pairing each rule with what enforces it. A rule already in the table with nothing enforcing it is a repeat: encode it now. Drop a rule once its mistake can't happen.
