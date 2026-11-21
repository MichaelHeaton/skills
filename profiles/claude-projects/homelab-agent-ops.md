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
repos:
  - MichaelHeaton/homelab-infra
  - MichaelHeaton/skills
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Terrarium-Agent
connectors:
  - iris-daily
---

Formerly "Nexus Migration" (renamed, LAB-1364). Homelab-scoped only; RCV and Flyers work lives in their own projects. The PRJ numbers above are a proposal to confirm.

## What do you want to work on

Run and improve the homelab's agent operations: role-based agents that pick up tickets on their own, the agent gateway and family Chat Assistant, and the personal assistant. Iris projects PRJ-24, PRJ-35 and PRJ-72 in the LAB space.

## Standing rules

- Homelab tooling and docs go in the repo the ticket names; skills content goes only in MichaelHeaton/skills.
- Stale facts to flag on sight: Kong (being replaced by agentgateway), old MCP server names.
