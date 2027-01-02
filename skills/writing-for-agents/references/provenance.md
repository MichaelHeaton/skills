# Provenance

Adapted from mattpocock/skills `skills/productivity/writing-for-agents` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Rewritten as a short version: goal, what to write, where it goes, skills, and a last check. It replaced the upstream text after a three-way test; the result is in `docs/design/skill-writing-guide.md`, and the scenarios are in `evals/writing-for-agents/`.
- Omitted upstream `SKILL-MECHANICS.md`. What the description costs and how a person-only skill is marked are now in `SKILL.md`; router skills are left out.
- Omitted upstream `agents/openai.yaml`.
- Added: a rule that must always hold, and that a script can test, becomes a hook, a lint rule or a CI check.

## Kept in meaning

- The ideas on context pointers, what goes in the main file, steps with a checkable end, known words and pruning.
