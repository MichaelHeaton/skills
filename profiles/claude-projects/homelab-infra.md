---
slug: homelab-infra
display_name: 🏗️ Homelab Infra
emoji: 🏗️
colour: teal
icon_status: proposed
status: draft
template: _template.md
example_ticket: LAB-1324
iris_projects:
  - to-confirm
iris_spaces:
  - LAB
repos:
  - MichaelHeaton/homelab-infra
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Terrarium-Agent
connectors:
  - iris-daily
---

Keep for now. Whether it folds into Homelab Agent Ops is decided in the walkthrough (LAB-1364).

## What do you want to work on

Infrastructure as code for the homelab: Proxmox, networking, Kubernetes, Vault and the CI/CD around them. Iris projects to confirm (candidates: PRJ-22, PRJ-23, PRJ-25, PRJ-65, PRJ-68) in the LAB space.

## Standing rules

- Read AGENTS.md and the network security doc in homelab-infra before any work; fix workload placement before proposing firewall rules.
- Update the docs a change affects in the same PR; if none, put `No doc impact: <reason>` in the PR description.
- Applies and stack launches stay gated on me.
