---
name: formal-verification
description: "Sets up or maintains a formal check (model checker, prover or code verifier) on code where a bug is costly and tests rarely reach it: races, retries, leases, state machines, parsers. Use when asked to model-check or prove code, or when code covered by a project verify skill changed without that check being rerun."
---

# Formal verification

A test checks the cases someone thought to write. A formal check covers every case in a stated scope. It pays off where a bug hurts and tests rarely reach: two runs racing for one lease, a retry that repeats a step, a state machine with gated moves.

## What good looks like

- **Seen to fail first.** Before trusting a pass, break the code on purpose (drop a check, reorder a step) and watch the check catch it for the reason you expect. A check that has never failed proves nothing.
- **Findings stay findings.** When the code breaks the property, report it with the steps that lead there. Don't weaken the property or the model until it passes, and don't change product code unless asked.
- **True to the code.** Every part of the model points at code a reviewer can open. One atomic step in the code is one step in the model.
- **Honest about scope.** Say the bounds, the assumptions and what's left out. A pass covers the model, not the system.
- **Plain words.** The property and the harm in one sentence each; a counterexample as a short list of steps in the code's own names.
- **Cheap to rerun.** One command, a pinned tool version, a short run.
- **Runs where it's been tested.** Use a tool that already runs on a machine or runner that has been tested. Ask before downloading and running a new one.

## Setting up a new check

1. Pick the target from the code: the promise whose break costs most and that tests reach least. Ask only what the code can't tell you.
2. Pick the tool from the question. Ordering and race questions suit a model checker over a small model (TLA+ by default). "Every input" questions suit a verifier that runs on the code, or generated-input tests when the language has none.
3. Verify one property, seen to fail first.
4. Leave a project-local verify skill where the repo keeps its skills (for Claude Code, `.claude/skills/<name>/SKILL.md`). It names the files and functions it covers, the commit where the model last matched the code, the command to run, and how to tell a bug from a model error.
5. Before hand-off, follow that skill as the next agent would, on a scratch change that breaks the property. It must catch it. Then drop the scratch change.

## Bringing a check back in line

When covered code changed without the check being rerun:

1. Run the check as it is and note the result. An old pass may describe code that no longer exists.
2. Read every change to the covered code since the recorded commit, including code that moved or was renamed, and new code that touches the guarded state.
3. Update the model from the code before rerunning, not to make it pass. Change a property only when the promise changed on purpose, and cite the evidence (a doc comment, a test, the commit message).
4. Rerun. On a pass, break the new code and confirm it's still caught. On a fail, replay the steps against the real code: if a step can't happen, fix the model; if every step can, it's a bug, so name the commit that brought it in.
5. Move the recorded commit forward only once the model matches the code at that commit.

Report each check as in sync, updated, bug or blocked (with the reason). Keep model updates in a change of their own, apart from any product fix.
