# Claude project setup: UI checklist (LAB-1364)

Project settings are not API-managed, so each project is set up by hand in claude.ai from its file in this folder. Do one project at a time and confirm each on the ticket. Nothing here needs a secret.

## Existing claude.ai projects: what happens to each (Michael, LAB-1364)

| Existing project | Becomes | Profile |
| --- | --- | --- |
| Nexus Migration | rename to Homelab Agent Ops | `homelab-agent-ops` |
| (new) | Nexus | `nexus` |
| Skills | keep | `skills` |
| Agent Terrarium | keep | `agent-terrarium` |
| Colony Protocol Migration | rename to Colony Protocol | `colony-protocol` |
| (new) | Flyers Cycling Club | `flyers-cycling-club` |
| (existing RVC setup) | rename to Ride Cedar Valley | `ride-cedar-valley` |
| Homelab Infra | archive (Homelab Agent Ops covers it) | none |
| Memex to Iris migration | archive (retired with the memex repos) | none |
| Ticket Design testing | still to confirm in the walkthrough | none |

## Before you start

1. Run the lint: `python3 scripts/claude_projects.py lint`. It must print `OK`.
2. Open the project's file (`profiles/claude-projects/<slug>.md`). Every value below comes from it. A value of `to-confirm` means decide it now and update the file in a PR first.
3. Check `icon_status` is `approved`. If it is `proposed`, approve it on the ticket before applying.

## Per project

| # | Where in claude.ai | Set it to | Source field |
| --- | --- | --- | --- |
| 1 | Project name | the display name, emoji first | `display_name` |
| 2 | Project colour / icon | the colour named in the file | `colour`, `emoji` |
| 3 | General > "What do you want to work on?" | the paragraph under that heading | section "What do you want to work on" |
| 4 | Memory > Project instructions | the output of `python3 scripts/claude_projects.py render <slug> --ticket-url <tracker tickets base URL, no trailing slash>`, pasted whole. The profile's `template` field says which shared template it uses (`_template.md` for the homelab projects, `_template-club.md` for the clubs; for `template: own`, the section "Project instructions") | template plus "Standing rules" |
| 5 | Models | Coordinator and Threads as listed; turn on "Continue threads automatically when usage limits reset" when `continue_on_reset` is true | `models_coordinator`, `models_threads`, `continue_on_reset` |
| 6 | Cloud environment | the environment named, which must already be set up from its file in `profiles/cloud-environments/` (see that folder's `_ui-checklist.md`) | `environment` |
| 7 | Repositories | exactly the repos listed, nothing else | `repos` |
| 8 | Connectors | the daily Iris connector (`/mcp/daily`) only. Full `iris-mcp` is off everywhere; switch it on in a single session only for one-off work the daily connector cannot do (CRM imports, wiki), then off. Until LAB-1321 lands, the agent projects still list `iris-mcp`; the profile states the target | `connectors` |

## Check it worked

1. Reopen the project settings: each of rows 1 to 8 shows what the file says, and the instructions end with `Dates and times in Mountain.`
2. In the project's instructions, search for `LAB-1352` and `The ticket is the one source of truth` (every project), plus `Agent Author PR` and `PR Review Post` (homelab projects) or `No pull requests yet` (clubs). Each is found once.
3. Reply on LAB-1364 with the project name and "applied". If something differs from the file, say which row.

## When a template changes

Change `_template.md` or `_template-club.md` in a PR, let the lint pass, merge, then repeat row 4 only for every kept project that uses that template. The project files only change when a project's own settings change.
