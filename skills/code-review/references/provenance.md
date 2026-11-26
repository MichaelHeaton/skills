# Provenance

Adapted from mattpocock/skills `skills/engineering/code-review` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- Desk-only note: parallel sub-agents for Standards/Spec; coordinators run axes sequentially unless human approves.
- Omitted upstream `agents/openai.yaml`.
- Description shortened for harness (still names Standards + Spec and fixed-point review).
- Spec discovery: **Iris** ticket keys (`LAB-…`, `Part of LAB-…` in commits/PR) before GitHub `#` issue refs; `docs/design/` on the search path.
- Setup gate points at adapted `setup-matt-pocock-skills` / `docs/agents/issue-tracker.md`.

## Kept in meaning

- Two-axis parallel sub-agent review, smell baseline, aggregation without cross-axis reranking.
