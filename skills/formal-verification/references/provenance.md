# Provenance

The ideas come from two pstack skills, `create-formal-verification-skill` and `maintain-formal-verification-skill` (https://github.com/cursor/plugins, `pstack/skills`, MIT, Copyright (c) 2026 Lauren Tan), at commit `7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9`. The licence is in `../LICENSE`.

This skill is a rewrite in our own words, not a copy. It merges the two into one, keeps their principles (seen to fail first, findings stay findings, true to the code, honest about scope, kept in step with the code, prove it before hand-off), and adds one of our own: use a tool that runs on a machine or runner already tested here.

The pstack `statechart` skill, which drew TLC results as a chart, is not carried over. Its scripts install Java and TLC from the network and were never run here; the verify skill reads the model checker's counterexample directly.
