---
slug: skills
display_name: 🧰 Skills
emoji: 🧰
colour: purple
icon_status: approved
status: draft
template: _template.md
example_ticket: LAB-1324
iris_projects:
  - PRJ-74
  - PRJ-67
iris_spaces:
  - LAB
repos:
  - MichaelHeaton/skills
  - MichaelHeaton/ai-skills
  - MichaelHeaton/homelab-infra
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Home
telemetry_label: project=skills
connectors:
  - iris-daily
---

Keep (Michael, LAB-1364). ai-skills stays listed until it is archived (LAB-1326). Iris projects and spaces are proposed on LAB-1364 for one-line approval.

## What do you want to work on

Consolidate my AI skills into one repo, MichaelHeaton/skills, serving every agent role and harness, then retire the old ai-skills repo. Iris project PRJ-74 in the LAB space; friction found along the way goes to PRJ-67.

## Standing rules

- MichaelHeaton/skills is the target and the only place new skill content is written. Never edit, move or delete anything in ai-skills until its migration ticket is groomed and I approve it.
- Design is decided only where I have said so; don't file tickets that read as decisions.
- Prefer deterministic scripts and runbooks over prompts for repeatable steps.
- Flag stale facts on sight (the repo lint carries the list) and name them on the ticket.
