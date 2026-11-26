---
name: setup-matt-pocock-skills
description: One-time repo setup for engineering skills — issue tracker, domain doc layout, and agent steering pointers. User-invoked only.
disable-model-invocation: true
---

# Setup engineering skills

Scaffold the per-repo configuration that the engineering skills assume:

- **Issue tracker**: where planned work is recorded (default **Iris** when `iris-tickets` is installed — see [references/adaptation.md](./references/adaptation.md))
- **Triage labels**: only when the `triage` skill is installed (not in this repo yet)
- **Domain docs**: `GLOSSARY.md`, `docs/adr/`, and how to use `docs/design/` in this repo

This is a prompt-driven skill, not a deterministic script. Explore, present what you found, confirm with the user, then write.

Read [references/adaptation.md](./references/adaptation.md) before editing templates so you do not silently pretend the upstream GitHub-first tracker applies here.

## Who invokes this skill

**Human-only** — run once per repo at the desk before the first `/implement` or full Pocock pipeline slice.

## Process

### 1. Explore

Look at the current repo to understand its starting state. Read whatever exists; don't assume:

- `git remote -v`: which GitHub repo this is (PRs still land here; work may be tracked in Iris).
- `AGENTS.md` and `CLAUDE.md` at the repo root: does either exist? Is there already an `## Agent skills` section?
- `GLOSSARY.md` and `GLOSSARY-MAP.md` at the repo root, and the legacy `CONTEXT.md` / `CONTEXT-MAP.md`. If a legacy file exists, offer to `git mv` it to its `GLOSSARY` name and rewrite those names in `docs/agents/domain.md`.
- `docs/adr/` and any `src/*/docs/adr/` directories; `docs/design/` for in-flight design in repos that use it
- `docs/agents/`: prior output from this skill
- `skills/iris-tickets/`: if present, Iris is the likely tracker
- `.scratch/`: local-markdown tracker convention (optional alternate)
- Is the `triage` skill installed? If not, skip triage labels (Section B).
- Monorepo signals: a `pnpm-workspace.yaml`, a `workspaces` field in `package.json`, or a populated `packages/*` with its own `src/` (offer multi-context in Section C when present).

### 2. Present findings and ask

Summarise what's present and what's missing. Then take the sections in order.

**Section A: Issue tracker.**

> When `skills/iris-tickets/` is present, recommend **Iris** (ticket keys like `LAB-1549`), using `iris-tickets` for `work_type` and [references/issue-tracker-iris.md](./references/issue-tracker-iris.md) as the written convention.

Still offer alternates when the user insists:

- **Iris** (recommended here): write [references/issue-tracker-iris.md](./references/issue-tracker-iris.md) content to `docs/agents/issue-tracker.md`
- **GitHub Issues**: [references/issue-tracker-github.md](./references/issue-tracker-github.md)
- **GitLab**, **local markdown**, or **other**: upstream templates under `references/`

Record the choice in `docs/agents/issue-tracker.md`. Do not configure `gh issue create` as the default when Iris is selected.

**Section B: Triage labels.** Skip when `triage` is not installed.

**Section C: Domain docs.** Default **single-context** (`GLOSSARY.md` + `docs/adr/` at repo root). Offer **multi-context** (`GLOSSARY-MAP.md` + per-context glossaries) when exploration found monorepo signals. Note optional `docs/design/` per [references/domain.md](./references/domain.md).

### 3. Confirm and edit

Show drafts of:

- The `## Agent skills` block for `CLAUDE.md` or `AGENTS.md`
- `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, and optionally `docs/agents/triage-labels.md`

Let the user edit before writing.

### 4. Write

**Pick the file to edit:**

- If `AGENTS.md` exists, edit it (canonical per Q6 in `docs/design/skills-repo-structure.md`).
- Else if `CLAUDE.md` exists, edit it — keep it a short import of `AGENTS.md` when both will exist.
- If neither exists, ask the user which to create; prefer creating **`AGENTS.md`**.

Never create `AGENTS.md` when `CLAUDE.md` already exists as the only steering file, or vice versa, without the user's explicit choice.

If an `## Agent skills` block already exists in the chosen file, update its contents in place rather than appending a duplicate. Don't overwrite user edits to the surrounding sections.

The `## Agent skills` block:

```markdown
## Agent skills

### Issue tracker

[one-line summary]. See `docs/agents/issue-tracker.md`.

### Domain docs

[single-context or multi-context]. See `docs/agents/domain.md`.
```

Include `### Triage labels` only when Section B ran.

Write `docs/agents/domain.md` from [references/domain.md](./references/domain.md) (includes `docs/design/` note for this repo).

### 5. Done

Tell the user setup is complete and which skills read these files (`implement`, `code-review`, Pocock wrappers). They may edit `docs/agents/*.md` directly later.
