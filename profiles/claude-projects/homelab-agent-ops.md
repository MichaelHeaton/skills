---
slug: homelab-agent-ops
display_name: 🛰️ Homelab Agent Ops
emoji: 🛰️
colour: blue
icon_status: approved
status: draft
template: _template.md
example_ticket: LAB-1324
iris_projects:
  - PRJ-22
  - PRJ-23
  - PRJ-24
  - PRJ-25
  - PRJ-26
  - PRJ-35
  - PRJ-65
  - PRJ-67
  - PRJ-68
  - PRJ-72
  - PRJ-73
iris_spaces:
  - LAB
  - OPS
repos:
  - MichaelHeaton/homelab-infra
  - MichaelHeaton/homelab-dispatch
  - MichaelHeaton/workstation-devops
  - MichaelHeaton/platform-bootstrap
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Home
telemetry_label: project=homelab-agent-ops
connectors:
  - iris-daily
---

Formerly "Nexus Migration", and it now also covers what the dropped Homelab Infra project did (Michael, LAB-1364, 21 Nov 2026). Icon, name and repo map approved. The Iris projects and spaces are proposed on LAB-1364 for one-line approval, which is why the file is still a draft.

## What do you want to work on

Run and improve the homelab: its infrastructure as code, the agent gateway and family Chat Assistant, role-based agents that pick up tickets on their own, backups, power and the smart home. Iris projects PRJ-22 to 26, 35, 65, 67, 68, 72 and 73, in the LAB and OPS spaces.

## Standing rules

- Read AGENTS.md and the network security doc in homelab-infra before any work; fix workload placement before proposing firewall rules.
- Update the docs a change affects in the same PR; if none, put `No doc impact: <reason>` in the PR description.
- Homelab tooling and docs go in the repo the ticket names; skills content goes only in MichaelHeaton/skills.
- Flag the old API gateway (being replaced by agentgateway) and old MCP server names on sight.
