---
slug: home
name: Home
status: draft
purpose: Agent sessions for the homelab, Nexus, skills, Terrarium and Colony Protocol work. Replaces Terrarium-Agent; migrate its settings first.
project_label_var: OTEL_RESOURCE_ATTRIBUTES
projects:
  - homelab-agent-ops
  - nexus
  - skills
  - agent-terrarium
  - colony-protocol
network_allowlist:
  - [[ grafana.loki_host ]]
  - [[ grafana.otlp_host ]]
  - to-confirm
env_vars:
  - CLAUDE_CODE_ENABLE_TELEMETRY=1
  - OTEL_METRICS_EXPORTER=otlp
  - OTEL_LOGS_EXPORTER=otlp
  - OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
secrets:
  - loki_write | Loki write token for this environment's agent logs, injected by the proxy for the Loki host, never in the container | minted in the Grafana Cloud access policies with the logs:write scope only, named for this environment | source: [[ vault.terrarium_home_loki_write ]] | rotation: mint a new token, replace the environment's network secret in claude.ai, confirm new logs arrive, revoke the old token
  - otlp_write | Metrics write token for this environment, injected by the proxy for the OTLP host, never in the container | minted in the Grafana Cloud access policies with the metrics:write scope only, named for this environment | source: [[ vault.terrarium_home_otlp_write ]] | rotation: mint a new token, replace the environment's network secret in claude.ai, confirm new metrics arrive, revoke the old token
---

## Notes

- Trust boundary: the homelab. Only the five projects above run here; no club project may use this environment, and no club may hold these tokens.
- The project label is a per-project value of `OTEL_RESOURCE_ATTRIBUTES` (`project=<slug>`, from each project's `telemetry_label`), not a separate environment. How it reaches a session is an open question on LAB-1364.
- The allowlist holds placeholders for the two telemetry hosts, filled from the local answer file. `to-confirm` stands for the rest of the live allowlist, to be captured from the Terrarium-Agent settings before migration.
- Token re-issue is LAB-1256.
