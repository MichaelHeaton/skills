# Cloud environment setup: UI checklist (LAB-1364)

claude.ai cloud environments are not API-managed, so each one is created or updated by hand from its file in this folder. One environment per trust boundary: `Home`, `Flyers`, `Ride Cedar Valley`. Nothing in the files is a secret; secrets are listed by reference only, and their values never enter the repo, the ticket or chat.

## Before you start

1. Run the lint: `python3 scripts/claude_projects.py lint`. It must print `OK`.
2. Open the environment's file (`profiles/cloud-environments/<slug>.md`). `to-confirm` entries and `[[ ... ]]` placeholders are filled in below from your local answer file; a `to-confirm` means decide it now and update the file in a PR first.
3. Migrating `Home` from Terrarium-Agent: open Terrarium-Agent in claude.ai and write down its network allowlist and variable names (not secret values) and compare them with `home.md`. Add anything missing to the file in a PR. Keep Terrarium-Agent until every project that uses it is on `Home` and logs arrive.

## Per environment

| # | Where in claude.ai | Set it to | Source field |
| --- | --- | --- | --- |
| 1 | Environment name | the name in the file | `name` |
| 2 | Network access | the allowlist entries, with each `[[ ... ]]` replaced from your answer file | `network_allowlist` |
| 3 | Environment variables | each `NAME=value` line, exactly | `env_vars` |
| 4 | Network secrets (injected by the proxy, never in the container) | one entry per secret reference, pasted from the store named in its `source:` | `secrets` |

## Mint or re-issue a token (LAB-1256)

For each secret reference in the file, in this order and stopping at each check:

1. Mint a new token as the `mint` text says, with only the scope it names, tagged to this environment. One token per environment: never copy a token from another environment.
2. Store it at the `source:` location (the answer file says where), not in a file or chat.
3. Paste it into the environment's network secret for that host in claude.ai.
4. Check it worked: start a session in a project that uses this environment and confirm new logs and metrics arrive in Agent Terrarium, tagged with the project's label.
5. Revoke the old token. Check: a session started now still reports telemetry.

## Check it worked

1. Reopen the environment: rows 1 to 4 match the file, and no `to-confirm` or `[[ ... ]]` text is left in the claude.ai fields.
2. Each project listed in the file shows this environment in its project settings.
3. Reply on LAB-1364 with the environment name and "applied".

## Project label

Telemetry for a project is told apart by a label, not by a separate environment: the value `project=<slug>` (the project's `telemetry_label`) for the variable named in the file's `project_label_var`. Every project's label is in its file. How the label reaches a session is an open question on LAB-1364; until it is decided, nothing sets it.
