# Provenance

Adapted from mattpocock/skills `skills/productivity/grill-me` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Says that agents call `grilling` directly; otherwise a single Skill-tool line, as upstream.
- `disable-model-invocation: true` preserved (user-invoked only); documented exception in `docs/design/skill-writing-guide.md`.
- Description notes user-invoked-only.

## Kept in meaning

- Thin wrapper: only invokes `grilling` via the Skill tool.
- Does not call other user-invoked skills or reimplement grilling in prose.
