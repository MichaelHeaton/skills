---
slug: agent-terrarium
display_name: 🍣 Agent Terrarium
emoji: 🍣
colour: orange
icon_status: approved
status: draft
template: _template.md
example_ticket: LAB-1324
iris_projects:
  - none-yet
iris_spaces:
  - OPS
repos:
  - MichaelHeaton/agent-terrarium
  - MichaelHeaton/homelab-infra
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Home
telemetry_label: project=agent-terrarium
connectors:
  - iris-daily
---

Keep; its 🍣 style is the model for the other icons (Michael, LAB-1364). I found no Iris project for it (`none-yet`); a project may need creating. Space OPS is a proposal for one-line approval on LAB-1364.

## What do you want to work on

Agent Terrarium: where agent logs, metrics and metadata from every project's Terrarium-Agent cloud environment land and are observed. No Iris project yet; tickets in the OPS space (proposed).

## Standing rules

- Agent logs, metrics and metadata flow here from every project's Terrarium-Agent cloud environment; keep that path working and don't log secrets or ticket bodies.
