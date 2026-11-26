# Provenance

Adapted from mattpocock/skills `skills/engineering/setup-matt-pocock-skills` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`.

## Changed

- **Substantial adaptation** for Iris + `docs/design/`: see [adaptation.md](./adaptation.md) (no environment-specific install handoff).
- New [issue-tracker-iris.md](./issue-tracker-iris.md); [domain.md](./domain.md) adds `docs/design/` and keeps upstream multi-context tree; upstream tracker templates copied to `references/`.
- Omitted upstream `agents/openai.yaml`.
- Human-only framing; Q6 **AGENTS.md** canonical file-selection and in-place `## Agent skills` update restored.
- Explore step: restored legacy `CONTEXT.md` migration, monorepo signals, and `src/*/docs/adr/` checks from upstream.

## Kept in meaning

- Explore → confirm → write `docs/agents/*` and `## Agent skills` steering block.
- Single-context domain layout default; optional multi-context when monorepo signals exist.
