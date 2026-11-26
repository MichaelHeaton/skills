# Adaptation: skills repo vs upstream setup

Upstream `setup-matt-pocock-skills` @ `6f7f783…` assumes **GitHub Issues** as the default tracker, `gh` CLI conventions, and optional `triage` label creation. This copy keeps the skill **name** and process shape so harness paths stay stable, but changes defaults for repos that use **Iris** and this repo's layout.

## What changed

| Topic | Upstream | This repo |
| --- | --- | --- |
| Default tracker | GitHub Issues (`issue-tracker-github.md`) | **Iris** (`issue-tracker-iris.md` → `docs/agents/issue-tracker.md`) |
| Ticket filing | `gh issue create` | **`iris-tickets` skill** + Iris tooling (`skills/iris-tickets/SKILL.md`) |
| Work types | (not in upstream tracker docs) | **`work_type`** on every Iris ticket per `iris-tickets` |
| In-flight design | `GLOSSARY.md` + `docs/adr/` only | Also **`docs/design/`** for program notes until promoted to ADRs |
| PR linkage | GitHub-native blocking edges | **`Part of LAB-xxxx`** in PR body; Iris links are manual until adapter skills land |
| Triage labels | Section B + `gh label create` | **Skipped** until `triage` skill is imported |
| `agents/openai.yaml` | Present upstream | **Omitted** (harness display metadata) |

## What stayed

- Lazy creation of `GLOSSARY.md` / `docs/adr/` (via `domain-modeling`)
- `docs/agents/` as the agent-readable configuration directory
- Optional GitHub/GitLab/local templates under `references/` for other repos the human may point this skill at
