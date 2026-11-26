# Adaptation: MichaelHeaton/skills vs upstream setup

Upstream `setup-matt-pocock-skills` @ `6f7f783…` assumes **GitHub Issues** as the default tracker, `gh` CLI conventions, and optional `triage` label creation. This copy keeps the skill **name** and process shape so harness paths stay stable, but changes defaults for Michael's stack.

## What changed

| Topic | Upstream | This repo |
| --- | --- | --- |
| Default tracker | GitHub Issues (`issue-tracker-github.md`) | **Iris** (`issue-tracker-iris.md` → `docs/agents/issue-tracker.md`) |
| Ticket filing | `gh issue create` | **`iris-tickets` skill** + Iris MCP (see `references/iris-capabilities.md` when rendered) |
| Work types | (not in upstream tracker docs) | **`work_type`** on every Iris ticket per `iris-tickets` |
| In-flight design | `GLOSSARY.md` + `docs/adr/` only | Also **`docs/design/`** for program notes until promoted to ADRs |
| PR linkage | GitHub-native blocking edges | **`Part of LAB-xxxx`** in PR body; Iris links are manual until adapter skills land |
| Triage labels | Section B + `gh label create` | **Skipped** until `triage` skill is imported |
| `agents/openai.yaml` | Present upstream | **Omitted** (harness display metadata) |

## What stayed

- Lazy creation of `GLOSSARY.md` / `docs/adr/` (via `domain-modeling`)
- `docs/agents/` as the agent-readable configuration directory
- Optional GitHub/GitLab/local templates under `references/` for other repos the human may point this skill at

## One-time steps after running setup (Mac)

1. Run **`/setup-matt-pocock-skills`** once in the skills repo (or target repo).
2. Confirm **`docs/agents/issue-tracker.md`** describes Iris and points at `iris-tickets`.
3. Confirm **`docs/agents/domain.md`** mentions `docs/design/`.
4. Add **`## Agent skills`** block to root `AGENTS.md` or `CLAUDE.md` when the human picks which file to create.
5. Optionally create stub **`GLOSSARY.md`** and **`docs/adr/`** (or let `grill-with-docs` create them lazily).
6. Pin this branch or merge, then symlink skill directory names from `~/Projects/personal/skills/skills/<name>` (see Project batch-4 handoff).