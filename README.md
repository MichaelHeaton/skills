# skills

## Glossary

[GLOSSARY.md](GLOSSARY.md) is the master glossary: one meaning for each term, for people and agents. How entries are written: [docs/glossary-format.md](docs/glossary-format.md). Checked by `python3 -m unittest scripts.tests.test_glossary`.

## Claude project profiles

`profiles/claude-projects/` holds the shared project-instruction template and one file per Claude project (name, icon, colour, scope, repos, models, instructions), plus the [UI checklist](profiles/claude-projects/_ui-checklist.md). Check with `python3 scripts/claude_projects.py lint`; tests: `python3 -m unittest scripts.tests.test_claude_projects`.

## Skills usage and inventory

[docs/design/skill-usage-and-improvement.md](docs/design/skill-usage-and-improvement.md) is the proposal for logging skill use, judging value and the improvement loop (LAB-1521). [docs/skills-inventory.md](docs/skills-inventory.md) lists every skill, role and rule with a last-changed date and a staleness flag.

## Headless runner wrapper

`scripts/run-headless-role.sh` runs one role as `claude -p` on an API key (design: [docs/design/headless-runner.md](docs/design/headless-runner.md)). Role `pr-reviewer` takes `--pr`, `--tool-set` and `--allow-repo` and runs the prompt in `profiles/routines/pr-reviewer.md` (LAB-1632). Tests: `python3 -m unittest scripts.tests.test_run_headless_role`.

## Routine prompts

`profiles/routines/` holds the exact prompt text of the claude.ai routines `coder` and `pr-reviewer` (LAB-1612). These files are the source of truth: the live routines are deployed from them, with a drift check, and how that deploy works is its own ticket (Michael's decision on LAB-1612). Change a prompt here only, never by hand in the routine. Guards: `python3 -m unittest discover -s tests`.
