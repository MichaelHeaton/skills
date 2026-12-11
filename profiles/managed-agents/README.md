# Managed Agents (LAB-1370)

Agent roles run as Claude Managed Agents: Anthropic hosts the sandbox, the schedule and the session history, and the
monthly API credits cover the usage when the Console organization is the credit-linked one. Nothing runs in the homelab.

| File | What it is |
| --- | --- |
| `agents/pr-reviewer.md` | The PR reviewer: Sonnet 5.5, built-in tools without web search or fetch, posts only through PR Review Post |
| `environments/agents-cloud.yaml` | Cloud sandbox, GitHub hosts only, `gh` and `jq` installed |
| `vaults/agents.yaml` | The vault; its one credential (`GH_TOKEN`) is added in the Console, never in this repo |
| `deployments/pr-reviewer-hourly.md` | Hourly at minute 17, Mountain time, 3 USD cap per run |

Files refer to each other by relative path; `ant apply` fills in the ids and records them in `claude-lock.json`,
which is committed. Re-running `ant apply` from this folder updates what changed.

## Apply (Michael, on the Mac, from this folder)

1. `ant auth login` once, signed in to the credit-linked Console organization.
2. `ant apply` (the first time: `ant apply agents/pr-reviewer.md environments/agents-cloud.yaml vaults/agents.yaml deployments/pr-reviewer-hourly.md`).
3. In the Console, open the vault `agents` and add an environment variable credential `GH_TOKEN` (allowed hosts
   `api.github.com`, `github.com`), holding a fine-grained token with Contents read, Pull requests read and Actions
   read and write on the agent repositories.
4. `ant beta:deployments run --deployment-id <id from claude-lock.json>` for a first manual run.

## Pause

`ant beta:deployments pause --deployment-id <id>`. The plan-billed cloud scheduled task "agent reviewer" is the
fallback while this is tested.
