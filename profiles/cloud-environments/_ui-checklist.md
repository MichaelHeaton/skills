# Cloud environment setup: UI checklist (LAB-1364)

claude.ai cloud environments are not API-managed, so each one is created or updated by hand from its file in this folder. One environment per trust boundary: `Home`, `Flyers`, `Ride Cedar Valley`. Nothing in the files is a secret; secrets are listed by reference only, and their values never enter the repo, the ticket or chat.

## Before you start

1. Run the lint: `python3 scripts/claude_projects.py lint`. It must print `OK`.
2. Open the environment's file (`profiles/cloud-environments/<slug>.md`). `to-confirm` entries and `[[ ... ]]` placeholders are filled in below from your local answer file; a `to-confirm` means decide it now and update the file in a PR first.
3. `Home` is the old Terrarium-Agent, renamed in claude.ai, so its settings and tokens are already live. Compare `home.md` with the live environment once (network access, variable names, secret names; never values) and fix the file in a PR if they differ.

## Per environment

| # | Where in claude.ai | Set it to | Source field |
| --- | --- | --- | --- |
| 1 | Environment name | the name in the file | `name` |
| 2 | Network access | Limited, no extra domains, package managers on (the file says `none (package managers on)`); the two telemetry hosts are allowed by the network secrets, so do not add them | `network_allowlist` |
| 3 | Environment variables | each `NAME=value` line, exactly, with `[[ ... ]]` replaced from your answer file: `LOKI_URL` and `LOKI_HOST`. Do not add any `OTEL_*` variable; cloud environments drop them | `env_vars` |
| 4 | Setup script | paste the output of `make -s cloud-setup` run in agent-terrarium (about 472 lines; it holds no secrets) | `setup_script` |
| 5 | Network secrets (injected by the proxy, never in the container) | two entries of type Basic, one per host. Loki host: username `[[ grafana.loki_user ]]`, password the logs:write token. OTLP gateway host: username `[[ grafana.otlp_instance_id ]]`, password the metrics:write token. Passwords come from the store named in each `source:` | `secrets` |

## Mint or re-issue a token (LAB-1256)

For each secret reference in the file, in this order and stopping at each check:

1. Mint a new token as the `mint` text says, with only the scope it names, tagged to this environment. One token per environment: never copy a token from another environment.
2. Store it at the `source:` location (the answer file says where), not in a file or chat.
3. Paste it into the environment's network secret for that host in claude.ai.
4. Check it worked: start a session in a project that uses this environment and confirm new logs and metrics arrive in Agent Terrarium, labelled with this environment's `LOKI_HOST`.
5. Revoke the old token. Check: a session started now still reports telemetry.

## Check it worked

1. Reopen the environment: rows 1 to 5 match the file, and no `to-confirm` or `[[ ... ]]` text is left in the claude.ai fields.
2. Each project listed in the file shows this environment in its project settings.
3. Reply on LAB-1364 with the environment name and "applied".

## Telemetry label

Telemetry is told apart per environment, not per project: `LOKI_HOST` is the Loki host label and `terrarium.host` on metrics. Home keeps `claude-cloud`; the proposed values for the clubs are in their files and must differ from each other. All five homelab projects therefore show as one host. How a per-project label would reach a session is an open question on LAB-1364; until it is decided, nothing sets one.

## Role environments (not in this set)

The `coder` and `coordinator` cloud environments stay as dormant role environments for agents that run inside Claude. They are not part of the per-trust-boundary set above, are not to be archived, and are tracked on LAB-1256. There is no file for them until they are used again.
