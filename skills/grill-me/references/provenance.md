# Provenance

Adapted from mattpocock/skills `skills/productivity/grill-me` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Expanded from upstream’s single Skill-tool line into a short orchestrator body.
- `disable-model-invocation: true` preserved (user-invoked only); documented exception in `docs/design/skill-writing-guide.md`.
- “Who invokes this skill” clarifies coordinators call `grilling` directly, not this wrapper.
- Description notes user-invoked-only.

## Kept in meaning

- Thin wrapper: only invokes `grilling` via the Skill tool.
- Does not call other user-invoked skills or reimplement grilling in prose.
