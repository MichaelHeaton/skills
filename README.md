# skills

## Glossary

[GLOSSARY.md](GLOSSARY.md) is the master glossary: one meaning for each term, for people and agents. How entries are written: [docs/glossary-format.md](docs/glossary-format.md). Checked by `python3 -m unittest scripts.tests.test_glossary`.

## Standing rules

[rules/standing-rules.md](rules/standing-rules.md) is how work is done in every repo, by people and agents alike. Each line names what enforces it. Lessons go there or into a check, never only into an agent's memory. Checked by `python3 -m unittest scripts.tests.test_standing_rules`.

## Reason classes

[rules/reason-classes.md](rules/reason-classes.md) is the one list of reason classes an agent names when it hands a ticket back (the Go Tickets spec's list, word for word), how the hand-back is written, and the friction note when a class repeats. The groomer and coder roles use it. Checked by `python3 -m unittest scripts.tests.test_reason_classes`.

## Which machine gets which skill

[manifests/systems.json](manifests/systems.json) flags every skill for `personal`, `work` or both. A deploy reads it and installs only the skills flagged for the machine's system, so a skill reaches a machine because someone put it there, not because it was in the repo. Format and the editing rule: [manifests/README.md](manifests/README.md). Checked by `python3 -m unittest scripts.tests.test_systems_manifest`.

## Claude project profiles

`profiles/claude-projects/` holds the shared project-instruction template and one file per Claude project (name, icon, colour, scope, repos, models, instructions), plus the [UI checklist](profiles/claude-projects/_ui-checklist.md). Check with `python3 scripts/claude_projects.py lint`; tests: `python3 -m unittest scripts.tests.test_claude_projects`.

## Skills usage and inventory

[docs/design/skill-usage-and-improvement.md](docs/design/skill-usage-and-improvement.md) is the proposal for logging skill use, judging value and the improvement loop (LAB-1521). [docs/skills-inventory.md](docs/skills-inventory.md) lists every skill, role and rule with a last-changed date and a staleness flag.

## Update risk evaluation

[skills/update-risk-evaluation](skills/update-risk-evaluation/SKILL.md) evaluates one pending software update: what changes between the two versions, what to mitigate first, a risk rating with reasons and a recommended cook time, posted as one ticket comment. Cook times, risk multipliers and required mitigations are in its `config.json`; `scripts/update_eval.py` computes the same cook time and checks a comment's fields, for a person or a test. The role [roles/update-evaluator.md](roles/update-evaluator.md) runs the skill read-only (web fetch, ticket read, ticket comment, no shell): it works out the cook time from `config.json` by the rule in the skill's step 5, and puts friction under **Unknown** in its comment because it cannot create tickets. Tests: `python3 -m unittest scripts.tests.test_skill_update_risk_evaluation`.

## Morning brief

[skills/morning](skills/morning/SKILL.md) is Michael's morning brief from Iris: the tickets waiting on him, then every open ticket that is overdue or due in the next 30 days, read from the shared report `due-next-30-days` by name (overdue first, each with its link, its due date in Mountain time and its days left; one line when nothing is due, and a different line when the report cannot be read). When the morning routine turns a mail into a ticket, its section 3 reads each PDF attachment with the Microsoft 365 connector's `read_resource` and writes the details into the ticket (account numbers masked to the last four), attaches the file only through `iris_files_upload_start` and a PUT of the `?as=file` copy (never inline base64 over about 20 KB), and otherwise links the original mail; an unreadable attachment is named on the ticket with a question for the missing detail. The brief itself stays read only. It is meant to replace the stock claude.ai `morning` account skill; deploying it to the account is done outside this repo (my-workbench deploys skills from here). Eval scenarios: `evals/morning/scenarios.json` and `evals/morning/mail-attachments.json`. Tests: `python3 -m unittest scripts.tests.test_skill_morning`.

## Headless runner wrapper

`scripts/run-headless-role.sh` runs one role as `claude -p` on an API key (design: [docs/design/headless-runner.md](docs/design/headless-runner.md)). Role `pr-reviewer` takes `--pr`, `--tool-set` and `--allow-repo` and runs the prompt in `profiles/routines/pr-reviewer.md` (LAB-1632). In direct mode with the Iris and reviewer-post settings it is the API reviewer: Iris MCP, a `post_review` tool and the PR data read for it (LAB-1740). Tests: `python3 -m unittest scripts.tests.test_run_headless_role`.

## Routine prompts

`profiles/routines/` holds the instructions the claude.ai routines `coder` and `pr-reviewer` read from `main` through their fixed bootstraps (LAB-1612). These files are the source of truth: the live routines are deployed from them by a fixed bootstrap (LAB-1473). Each routine holds only its bootstrap, [coder.bootstrap.md](profiles/routines/coder.bootstrap.md) or [pr-reviewer.bootstrap.md](profiles/routines/pr-reviewer.bootstrap.md), which clones this repo at `main` and follows the role file, so a merge to `main` is the deploy and each run's comment names the commit it read (`instructions: skills@<sha>`). A bootstrap is replaced whole in its routine, never edited in place. Change a prompt here only, never by hand in the routine. Guards: `python3 -m unittest discover -s tests`.
