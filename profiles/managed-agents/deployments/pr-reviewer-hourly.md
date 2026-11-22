---
name: pr-reviewer hourly
agent: ../agents/pr-reviewer.md
environment_id: ../environments/agents-cloud.yaml
vault_ids:
  - ../vaults/agents.yaml
schedule:
  type: cron
  expression: "17 * * * *"
  timezone: America/Denver
budget:
  type: limit
  max_list_cost:
    amount: "300"
    currency: USD
---

Run one review pass now, as your instructions say.
