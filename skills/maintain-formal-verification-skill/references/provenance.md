# Provenance

Ported from pstack `maintain-formal-verification-skill` (https://github.com/cursor/plugins, `pstack/skills`, MIT, Copyright (c) 2026 Lauren Tan) at commit `7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9`, reviewed 21 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Frontmatter is `name` and `description` only. The Cursor-only invocation key and the Cursor wiring are dropped.
- Sibling skills are referenced by name, not by slash command; skills that are not ported are not referenced.
- Project-local skill paths follow the target repo (for Claude Code, `.claude/skills/<name>/`), not `.cursor/skills`.
- The description is in the third person.

## Kept in meaning

- **Able to fail**: a check is seen to fail on a broken variant before its pass is trusted.
- **Findings stay findings**: never weaken a property or model until it passes; a failure is reported as drift or a bug.
- **Honest about scope**: state bounds and what is left out.
- **Kept in step with the code**: move the last confirmed commit forward only after confirming the verification describes the code.
- **Prove it before you hand off**.
