# Cloud environment setup: UI checklist (LAB-1364)

claude.ai cloud environments are not API-managed, so each one is created or updated by hand from its file in this folder. One environment per trust boundary: `Home`, `Flyers`, `Ride Cedar Valley`. Nothing in the files is a secret; secrets are listed by reference only, and their values never enter the repo, the ticket or chat.

## Before you start

1. Run the lint: `python3 scripts/claude_projects.py lint`. It must print `OK`.
2. Open the environment's file (`profiles/cloud-environments/<slug>.md`). `to-confirm` entries and `[[ ... ]]` placeholders are filled in below from your local answer file; a `to-confirm` means decide it now and update the file in a PR first.
3. Migrating `Home` from Terrarium-Agent: open Terrarium-Agent in claude.ai and write down its network allowlist and variable names (not secret values) and compare them with `home.md`. Add anything missing to the file in a PR. Keep Terrarium-Agent until every project that uses it is on `Home` and logs arrive.

## Per environment

| # | Where in claude.ai | Set it to | Source field |
| --- | --- | --- | --- |
