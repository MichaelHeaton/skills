# Provenance

Ported from pstack `create-formal-verification-skill` (https://github.com/cursor/plugins, `pstack/skills`, MIT, Copyright (c) 2026 Lauren Tan) at commit `7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9`, reviewed 21 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Frontmatter is `name` and `description` only. The Cursor-only invocation key and the Cursor wiring are dropped.
- The generated project-local skill goes where the target repo keeps its skills (for Claude Code, `.claude/skills/<name>/SKILL.md`), not `.cursor/skills`.
- Other skills are named, not called by slash command. `statechart` is optional: when it is not installed, the generated skill reads the checker's counterexample directly.
- The description is in the third person.

## Kept in meaning

- **Able to fail**: a check is seen to fail on a broken variant before its pass is trusted.
- **Findings stay findings**: never weaken a property or model until it passes.
- **Honest about scope**: state bounds, assumptions and what is left out.
- **Kept in step with the code**: record covered files and the last confirmed commit.
- **Prove it before you hand off**: run the generated skill once on a scratch break.
