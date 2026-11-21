---
slug: ride-cedar-valley
name: Ride Cedar Valley
status: draft
purpose: Agent sessions for Ride Cedar Valley only. Its own telemetry tokens; no homelab token.
project_label_var: OTEL_RESOURCE_ATTRIBUTES
projects:
  - ride-cedar-valley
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
  - loki_write | Loki write token for this environment's agent logs, injected by the proxy for the Loki host, never in the container | minted in the Grafana Cloud access policies with the logs:write scope only, tagged to this club | source: [[ vault.terrarium_rcv_loki_write ]] | rotation: mint a new token, replace the environment's network secret in claude.ai, confirm new logs arrive, revoke the old token
  - otlp_write | Metrics write token for this environment, injected by the proxy for the OTLP host, never in the container | minted in the Grafana Cloud access policies with the metrics:write scope only, tagged to this club | source: [[ vault.terrarium_rcv_otlp_write ]] | rotation: mint a new token, replace the environment's network secret in claude.ai, confirm new metrics arrive, revoke the old token
---

## Notes

- Trust boundary: Ride Cedar Valley. Only that project runs here; no homelab token and no other club's token is ever placed in this environment.
- The project label is the `OTEL_RESOURCE_ATTRIBUTES` value `project=<slug>` from the project's `telemetry_label`. How it reaches a session is an open question on LAB-1364.
- The allowlist holds placeholders for the two telemetry hosts, filled from the local answer file. `to-confirm` stands for the rest of the allowlist, to be captured when the environment is created.
- Token minting for this environment is part of LAB-1256 (widened by Michael to cover the three environments).
