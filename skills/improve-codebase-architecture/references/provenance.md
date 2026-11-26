# Provenance

Adapted from mattpocock/skills `skills/engineering/improve-codebase-architecture` (https://github.com/mattpocock/skills, MIT, Copyright (c) 2026 Matt Pocock) at commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`, reviewed 26 Nov 2026. The licence is in `../LICENSE`; the record is in `../provenance.yaml`. `HTML-REPORT.md` is copied from the same upstream path with path tweaks (`/codebase-design` → backtick skill name).

## Changed

- Description notes user-invoked only; `disable-model-invocation: true` preserved.
- "Who invokes this skill" clarifies coordinators call model skills directly without the HTML report wrapper.
- Skill-tool calls to `codebase-design` unchanged (satisfied by batch 3 on PR #41).
- Design-folder alignment with imported `domain-modeling`.
- HTML-REPORT.md: skill references use backticks instead of slash commands.

## Kept in meaning

- YAGNI scoping, hot-spot scan, subagent exploration, deletion test.
- Temp-dir HTML report (Tailwind + Mermaid CDN), candidate cards, top recommendation.
- Grilling loop via `grilling`; glossary/ADR side effects via `domain-modeling`; design-it-twice via `codebase-design`.
