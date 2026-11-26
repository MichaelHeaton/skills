# Provenance

Adapted from mattpocock/skills `skills/engineering/grill-with-docs` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Expanded orchestrator body and “Who invokes this skill” (coordinators invoke `grilling` + `domain-modeling` directly).
- Neutral ticket wording; no repo- or employer-specific names.
- `disable-model-invocation: true` preserved.

## Kept in meaning

- User wrapper invokes both model skills via the Skill tool for the full session.
- Inline glossary/ADR updates through `domain-modeling`, not batched at the end.
- No markdown cross-links substituting for Skill-tool invocation.
