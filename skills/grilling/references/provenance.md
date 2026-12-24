# Provenance

Adapted from mattpocock/skills `skills/productivity/grilling` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Added a title heading and ticket grounding using neutral “ticketing system” wording (no environment-specific tracker names).
- Description mentions agent-ready tickets with open design branches.
- Subagent/fact-finding wording kept harness-neutral.
- **Serialized pacing:** one frontier question per assistant turn (upstream batches the full frontier per round). Details in `adaptation.md`.
- Added a past-decision check before an answer settles a branch. The idea is the challenge step of eugeniughelbur/obsidian-second-brain (https://github.com/eugeniughelbur/obsidian-second-brain), reviewed 24 Dec 2026; the wording is this repository's own and no text was copied.

## Kept in meaning

- Design-tree frontier, recommended answers per question.
- Wait for the user after each question; never assume unsettled decisions.
- Facts are looked up by the agent; decisions stay with the user.
- Session ends on empty frontier plus explicit shared-understanding confirmation.
