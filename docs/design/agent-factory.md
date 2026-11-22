# Design: the agent factory (dispatcher, identity broker, hosted agents)

Status: draft for Michael's review. Two choices decided (below); nothing is built. Sign-off: LAB-1370.
Source: Michael, 22 Nov 2026, 7:28 to 7:46 AM Mountain. He wants to stop relaying prompts between agents, to follow how others build
"software factories" instead of a self-built homelab runner, and to avoid another band-aid: the fine-grained personal token proposed for
the Managed Agents test (LAB-1370) was rejected because it makes the agent act as him and widens Actions write to seven repositories.
Reference: OpenAI's Performance Factory write-up (22 Nov 2026 reading), whose shape is close to what already exists here.

## Purpose

One design for how agent roles (coder, PR reviewer, PR fixer, groomer) are started, where they run, and what identity they act with, so
that the pieces built next do not have to be ripped out. It supersedes, if approved, the interim scheduled coordinator
([scheduled-coordinator.md](scheduled-coordinator.md)) and the homelab headless runner ([headless-runner.md](headless-runner.md)).

## The pattern, and what exists already

| Part | Industry pattern (OpenAI Performance Factory) | Here today | Gap |
| --- | --- | --- | --- |
| Task state | A task service with configured workflows: states, allowed moves, which steps need an engineer | Iris tickets: statuses, gated moves, structured waits, saved searches | None |
| Dispatch | A deterministic loop checks which tasks are ready and assigns them | An LLM coordinator prompt (NEXUS-1891), now two hourly plan-billed scheduled tasks | Make it a plain script |
| Triggers | Event subscriptions wake tasks: PR review comments, failed checks, a finished deploy | Hourly polling | GitHub events start runs |
| Runtime | Cloud execution, no laptops or hand-run boxes | Claude cloud sessions on the plan; a parked homelab pod (LAB-1329) | Managed Agents (LAB-1370) |
| Identity | A dedicated service identity, scoped, its actions distinguishable from people's | GitHub Apps for writes (coding-agents, pr-reviewer), but reads and dispatches go through Michael's GitHub connection | An identity broker |
| Review | A separate agent tries to disprove each result before people see it; people gate every merge | The PR reviewer role and PR Review Post; Michael merges | None |
| Self-repair and evals | A daily check turns tool and access failures into repair tasks; skills are backtested before rollout | Friction tickets by hand | Later |

## Proposed design

### 1. Agents hold read-only, short-lived tokens; every write is deterministic

An agent session never holds a write credential for GitHub. It reads the repository with a read-only GitHub App installation token
scoped to the one repository it needs and valid for at most an hour. Its output is data: a patch for a coder or fixer, a review body and
line comments for a reviewer. The dispatcher (part 2) applies that output through the paths that already exist and already hold the
guardrails: Agent Author PR (signed commits, no workflow files) for patches, PR Review Post (comment state only) for reviews.

This keeps every GitHub action attributable to an App, never to Michael, and keeps the rules about what may be written in code rather than
in a prompt.

### 2. A deterministic dispatcher

A plain script, not a model, does what the coordinator prompt does today:

1. Read the kill switch and the work: the agent-ready saved search, plus open App-authored pull requests that need a review or a fix.
2. Claim one item per free slot (cap from one setting).
3. Mint the token: a GitHub App installation token narrowed to the one repository and the permissions the role needs (the GitHub
   API takes `repositories` and `permissions` when the token is created). The App key is read from Vault through the workflow's signed
   identity, as Agent Author PR and PR Review Post already do; the dispatcher never prints it.
4. Start the agent session (part 3) with the ticket or pull request reference and the token.
5. Collect the session's output, apply it through Agent Author PR or PR Review Post, and write the outcome on the Iris ticket.

Proposed home: a GitHub Actions workflow in homelab-infra, because the Vault login, the App keys, both write paths and the homelab runner
are already there. It makes Anthropic API calls only, so it is not the Claude Code GitHub Action and the credit exclusion for that Action
does not apply (re-check the billing page before go-live).

### 3. Hosted agent runtime: Claude Managed Agents

Each role is a Managed Agents agent (model, prompt, tools); the environment is a cloud sandbox whose networking allows only GitHub (and
Iris, if the agent reads it). The dispatcher creates a session per item with the repository as a `github_repository` resource carrying the
minted read-only token. Nothing runs in the homelab except the dispatcher's workflow job. Usage bills against the monthly API credits
through the role's Console key.

The scheduled deployments feature of Managed Agents is not used: the dispatcher decides when to run, so selection stays deterministic.

### 4. Triggers

- GitHub events in the same workflow: a pull request opened or updated by the coding-agents App starts a review; a review with
  `Verdict: changes needed` or a failed check starts a fix.
- A schedule (hourly) as the sweep for agent-ready tickets and anything an event missed.
- Both call the same dispatcher entry point, so a run is identical however it starts.

### 5. Iris

Agents read the ticket. Writes to Iris (claim, comments, status, waits) are done by the dispatcher as an agent identity in Iris, so the
history shows an agent, not Michael (NEXUS-1022 agent identities, NEXUS-1388 leases).

## What happens to existing work

- Plan-billed scheduled tasks "agent reviewer" and "agent worker" (22 Nov 2026): interim only, switched off when the dispatcher runs.
- LAB-1329 (pod follow-ups): token minting moves into the dispatcher; the CronJob, the pod Iris sign-in and the image build are not needed.
- LAB-1368 (reviewer on the pod): its tool-set idea becomes the Managed Agents tool configuration; the pod pieces stop.
- LAB-1370 (Managed Agents test): kept, without the personal token. The first test is a session started by hand with a token minted by
  the dispatcher's token step.
- The headless runner and scheduled coordinator designs are marked superseded once this is approved.

## Decided (Michael, 22 Nov 2026, 7:51 AM Mountain)

1. Dispatcher host: the homelab runner, for now (Vault and the App keys are already there).
2. Cap: one item at a time while testing, so a bad run cannot burn the monthly credits in a day. Raised only on his approval.

## Open choice for Michael

Asked on LAB-1370: whether agents may comment on Iris tickets themselves through a read and comment Iris credential, or only the
dispatcher writes to Iris.

## Not in this design

Self-repair checks, skill backtesting and evals, auto-merge of low-risk pull requests. Each is a later ticket once runs are steady.
