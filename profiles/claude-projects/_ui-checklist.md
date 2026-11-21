# Claude project setup: UI checklist (LAB-1364)

Project settings are not API-managed, so each project is set up by hand in claude.ai from its file in this folder. Do one project at a time and confirm each on the ticket. Nothing here needs a secret.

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
| 4 | Memory > Project instructions | the output of `python3 scripts/claude_projects.py render <slug> --ticket-url <tracker tickets base URL>`, pasted whole (for `template: own`, the section "Project instructions") | template plus "Standing rules" |
| 5 | Models | Coordinator and Threads as listed; turn on "Continue threads automatically when usage limits reset" when `continue_on_reset` is true | `models_coordinator`, `models_threads`, `continue_on_reset` |
| 6 | Cloud environment | the environment named | `environment` |
| 7 | Repositories | exactly the repos listed, nothing else | `repos` |
| 8 | Connectors | the connectors listed (`iris-daily` is the daily Iris connector; full `iris-mcp` only where the file says so with a reason) | `connectors` |

## Check it worked

1. Reopen the project settings: each of rows 1 to 8 shows what the file says, and the instructions end with `Dates and times in Mountain.`
2. In the project's instructions, search for `Agent Author PR`, `PR Review Post` and `LAB-1352` (homelab-derived projects). Each is found once.
3. Reply on LAB-1364 with the project name and "applied". If something differs from the file, say which row.

## When a template changes

Change `_template.md` in a PR, let the lint pass, merge, then repeat rows 4 only for every kept project. The project files only change when a project's own settings change.
