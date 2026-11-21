---
slug: nexus
display_name: 🔗 Nexus
emoji: 🔗
colour: teal
icon_status: approved
status: draft
template: _template.md
example_ticket: NEXUS-1684
iris_projects:
  - PRJ-6
  - PRJ-7
  - PRJ-8
  - PRJ-9
  - PRJ-10
  - PRJ-11
  - PRJ-12
  - PRJ-19
  - PRJ-20
  - PRJ-27
  - PRJ-28
  - PRJ-40
  - PRJ-42
  - PRJ-43
  - PRJ-46
  - PRJ-47
  - PRJ-48
  - PRJ-49
  - PRJ-50
  - PRJ-51
  - PRJ-52
  - PRJ-53
  - PRJ-54
  - PRJ-55
  - PRJ-56
  - PRJ-57
  - PRJ-58
  - PRJ-59
  - PRJ-60
  - PRJ-61
  - PRJ-62
  - PRJ-69
  - PRJ-70
  - PRJ-71
iris_spaces:
  - NEXUS
  - LAB
repos:
  - MichaelHeaton/nexus
  - MichaelHeaton/nexus-sandbox
  - MichaelHeaton/iris
  - MichaelHeaton/platform-bootstrap
  - MichaelHeaton/homelab-infra
models_coordinator: Opus 5.5
models_threads: Sonnet 5.5 (Medium)
continue_on_reset: true
environment: Home
telemetry_label: project=nexus
connectors:
  - iris-daily
---

New project for Nexus-only work, split from Homelab Agent Ops (Michael, LAB-1364). platform-bootstrap is listed because AWS organisation and policy changes start there. homelab-infra is listed because Agent Author PR lives there. The Iris projects (every "Nexus Feature" and "Nexus on AWS" project) and spaces are proposed on LAB-1364 for one-line approval.

## What do you want to work on

Build Nexus, the platform that grows out of Iris: its features, the AWS foundation it runs on, and the Iris-to-Nexus migration. Iris projects are the Nexus Feature and Nexus on AWS projects in the LAB space; tickets in NEXUS.

## Standing rules

- AWS is CloudFormation, StackSets and SAM. No account IDs, secrets, hostnames or tenant IDs in the nexus repo.
