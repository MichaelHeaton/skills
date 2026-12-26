# Provenance

Adapted from mattpocock/skills `skills/productivity/grilling` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Added a title heading and ticket grounding using neutral “ticketing system” wording (no environment-specific tracker names).
- Description mentions agent-ready tickets with open design branches.
- Asks with buttons where the harness has a tool for it; a limit of 100 words per question.
- Keeps a record of the decisions, and the glossary through `domain-modeling`. This takes in upstream's separate
  `grill-with-docs` skill (`skills/engineering/grill-with-docs`, same commit), which this repository no longer carries.
- **Serialized pacing:** one frontier question per assistant turn (upstream batches the full frontier per round). Details in `adaptation.md`.
- Added a past-decision check before an answer settles a branch. The idea is the challenge step of eugeniughelbur/obsidian-second-brain (https://github.com/eugeniughelbur/obsidian-second-brain), reviewed 24 Dec 2026; the wording is this repository's own and no text was copied.

## Kept in meaning

- Only questions whose prerequisites are settled, each with a recommended answer (upstream calls this the design-tree
  frontier).
- Wait for the user after each question; never assume unsettled decisions.
- Facts are looked up by the agent; decisions stay with the user.
- The session ends when nothing is open and the user confirms the shared understanding.
