# Design: the agent factory (dispatcher, identity broker, hosted agents)

Status: draft for Michael's review. Decisions 2 to 4 are made and decision 1 (dispatcher host) is open (below); nothing is built.
Source: Michael, 22 Nov 2026, 7:28 to 7:46 AM Mountain. He wants to stop relaying prompts between agents, to follow how others build
"software factories" instead of a self-built homelab runner, and to avoid another band-aid: the fine-grained personal token proposed for
the Managed Agents test was rejected because it makes the agent act as him and widens Actions write to seven repositories.
Reference: OpenAI's Performance Factory write-up, as read by Michael on 22 Nov 2026 (<https://openai.com/index/how-openai-performance-factory-keeps-chatgpt-fast/>), whose shape is close to what already exists here.

## Purpose

One design for how agent roles (coder, PR reviewer, groomer; the PR fixer was retired into the coder) are started, where they run, and what identity they act with, so
that the pieces built next do not have to be ripped out. It supersedes, if approved, the interim scheduled coordinator
([scheduled-coordinator.md](scheduled-coordinator.md)) and the homelab headless runner ([headless-runner.md](headless-runner.md)).

## The pattern, and what exists already

| Part | Industry pattern (OpenAI Performance Factory) | Here today | Gap |
| --- | --- | --- | --- |
| Task state | A task service with configured workflows: states, allowed moves, which steps need an engineer | Iris tickets: statuses, gated moves, structured waits, saved searches | None |
| Dispatch | A deterministic loop checks which tasks are ready and assigns them | An LLM coordinator prompt, now two hourly plan-billed scheduled tasks | Make it a plain script |
| Triggers | Event subscriptions wake tasks: PR review comments, failed checks, a finished deploy | Hourly polling | GitHub events start runs |
| Runtime | Cloud execution, no laptops or hand-run boxes | Claude cloud sessions on the plan; a parked homelab pod | Managed Agents |
| Identity | A dedicated service identity, scoped, its actions distinguishable from people's | GitHub Apps for writes (coding-agents, pr-reviewer), but reads and dispatches go through Michael's GitHub connection | An identity broker |
| Review | A separate agent tries to disprove each result before people see it; people gate every merge | The PR reviewer role and PR Review Post; Michael merges | None |
| Self-repair and evals | A daily check turns tool and access failures into repair tasks; skills are backtested before rollout | Friction tickets by hand | Later |

## Proposed design

### 1. Agents hold read-only, short-lived tokens; every GitHub write is deterministic

An agent session never holds a write credential for GitHub. It reads the repository with a read-only GitHub App installation token
scoped to the one repository it needs and valid for at most an hour. A run that outlives its token ends: the session stops, the lease expires (part 3) and the next run starts with a new token; the dispatcher never extends a token. Its output is data: a patch for a coder or fixer, a review body and
line comments for a reviewer. The dispatcher (part 2) applies that output through the paths that already exist and already hold the
guardrails: Agent Author PR (signed commits, no workflow files) for patches, PR Review Post (comment state only) for reviews.

The GitHub token's value is visible inside the sandbox: the session receives it when it is created and needs it to clone and read. That is
acceptable because it is read-only, scoped to one repository and expires within an hour; a leaked token can read what the run could
already read and nothing more. The Iris credential is different (part 3): it is injected at egress and the sandbox sees only a
placeholder.

This keeps every GitHub action attributable to an App, never to Michael, and keeps the rules about what may be written in code rather than
in a prompt.

### 2. Start by ticket, not by the hour

Every agent run is started the same way: "start role R on ticket or pull request X". That entry point is a webhook (a
`workflow_dispatch` or `repository_dispatch` on the dispatcher workflow, called by the receiver or by Michael, which creates one Managed Agents session). Each caller has its own named credential,
and none is a personal token or any agent's:

| Caller | Credential |
| --- | --- |
| Scheduler | A dispatcher GitHub App installation token (Actions write on the dispatcher repository only), minted by the scheduler's own workflow through the same restricted Vault role as the receiver (below) |
| GitHub events (PRs, reviews, checks in any agent repository) | None in the repositories: the dispatcher App is subscribed to those events and GitHub delivers them to the receiver below, signed with the App's webhook secret (in Vault); the receiver checks the signature, then starts the run with the dispatcher App token |
| Michael, by hand | His own sign-in to GitHub (Run workflow), so the actor shows as him |
| Managed Agents completion webhook | A shared secret in Vault, checked by the receiver; it can only trigger the completion step for a session id in the dispatch record |

A GitHub Actions step cannot receive an HTTP webhook, and `workflow_dispatch` or `repository_dispatch` takes only a GitHub credential, so a
small **receiver** sits in front of the dispatcher workflow. It is a deterministic service (no model) that takes the App webhook and the
Managed Agents completion webhook, checks the signature or shared secret, and then calls GitHub with the dispatcher GitHub App
installation token (Actions write on the dispatcher repository only). It holds the two secrets and nothing else. Where it runs is decision 1.

Two GitHub Apps keep the receiver's reach small, because an App key can mint whatever its App is granted. A GitHub App's permissions are
set once for the whole App and every installation gets the same set, so the **dispatcher App** (read on pull request, review and check
events, no contents access, plus Actions write) has Actions write on every repository it is installed on, the agent repositories
included. What limits it is the key, not the App: no one holds the raw key. Every holder of the dispatcher App key (the receiver and the
scheduler's workflow) gets only a Vault role that issues the dispatcher-repository Actions-write token, so none of them can dispatch
workflows in an agent repository or read repository contents. A separate **read-token App**,
installed on the agent repositories with contents read, mints the agents' read-only tokens (part 2, last paragraph). Its key is
reachable only through the dispatch step's Vault role, never by the receiver or by an agent. A forwarding workflow in each agent repository was rejected: it would put a
dispatch credential in every repository, and a repository's `GITHUB_TOKEN` cannot dispatch a workflow in another repository anyway.

Anything can call it:

- A simple scheduler, every few minutes: reads the agent-ready saved search and the open App-authored pull requests that need a
  review or a fix, skips any ticket with an open lease, and calls the webhook once per free slot (cap 1 while testing).
- GitHub events: an agent pull request opened or updated starts a review; `Verdict: changes needed` or a failed check starts a fix.
- Michael, by hand, for one ticket.

A run is not tied to the scheduler's hour. The scheduler only hands out work; a session runs as long as the work needs.

The webhook step is deterministic: it checks the kill switch, writes a dispatch record (role, repository, pull request, head SHA,
ticket, session id), mints the read-only token for the one repository from the read-token App
(the GitHub API takes `repositories` and `permissions` when the token is created; the App key is read from Vault through the
workflow's signed identity, as Agent Author PR and PR Review Post do), and creates the session with the reference and the token.

### 3. The agent owns the ticket while it works: lease, heartbeat, notes

Decided by Michael (22 Nov 2026, 7:55 AM Mountain): agents take notes on the ticket as they go, and hold a lease that they keep alive.

1. **Claim.** The agent's first act is `iris_ticket_lease claim` with its run id. A refusal (held by another run, or cooling down
   after an expired lease) ends the session at once with nothing done.
2. **Heartbeat.** The agent extends the lease every 5 to 10 minutes while it works, and writes a short progress note on the ticket at
   the same time: what it has done, what it is doing next, where its work is (branch, patch, findings so far).
3. **Death.** If the session dies, hangs or runs out of budget, the lease is not extended, expires by itself, and after the cooldown
   the ticket is back in the queue (the QA watcher already does this; the `expired` count is the retry counter). The next agent reads the
   notes and carries on instead of starting over. A ticket that expires twice gets a person wait from the dispatcher (on its next sweep) instead of a third try.
4. **End.** The agent ends the lease with `finished` (output ready), `released` (needs a person's decision: it sets an exact wait
   first) or `cancelled`. A step only a person can do (a secret, an apply, a UI click, a push the job refuses) is not a wait: the
   agent files it as its own Hand step ticket for Michael, with the runbook. Both kinds of step have `origin` the parent and the
   title `Hand step: <what> for <REF>`. A step needed before the merge has a `blocks` link to the parent. A step after the merge
   has a `relates` link instead, and a criterion of its own. The pull request and the parent's comment only link the ticket (the
   fields are in roles/coder.md, Hand steps).

This needs each role to have its own Iris agent identity, scoped to read, comment, lease and the status moves its role makes (Iris
now accepts agent tokens, and the QA watcher is the first end-to-end proof). The credential sits in the Managed Agents
vault as a bearer credential for the Iris MCP address, so the agent never sees its value. Ticket history then shows the agent, not
Michael. These Iris credentials are the exceptions to decision 4's per-run credentials: each is a standing per-role credential because
Iris identities are per role and Iris cannot mint run-scoped tokens today. Each is limited to read, comment, lease and the
role's own status moves, and can be rotated or revoked in Vault.

The dispatcher writes to Iris too (the person wait, the PR link), so it has its own Iris identity, `iris-agent-dispatcher`, with its
own credential held by the dispatcher workflow, not by any agent session. Its scope is read tickets and saved searches, comment, set or
clear a wait and move a ticket to `pr_open` with the PR link. It cannot claim leases, close tickets or edit ticket fields, and it is a second standing
exception to decision 4. Its writes show in ticket history as the dispatcher, not as Michael.

Roles that PRs start (reviewer, fixer) hold no lease: their run is keyed to the pull request and head SHA, the dispatcher skips a
pull request that already has a run for that head, and the dispatcher, not the agent, counts a failed or timed-out run. After two
failed runs on the same head the dispatcher sets the person wait on the ticket (an exact ask) instead of a third try. For
ticket-started roles (coder, groomer) the same actor sets the person wait after two lease expiries, since an expired agent cannot.

### 4. Writes to GitHub stay deterministic

When a session finishes, Managed Agents sends a webhook. A completion step (same workflow) collects the session's output and applies it.
It takes the target (repository, pull request, head SHA, ticket) only from the dispatch record written when the run started, keyed by
session id; whatever the session sends back for those fields is ignored, and output for a head that is no longer current is dropped.
It applies a patch through Agent Author PR (signed commits, no workflow files), a review through PR Review Post (comment state only). Then it
writes the PR link on the ticket. The agent never holds a GitHub write credential.

### 5. Hosted agent runtime: Claude Managed Agents

Each role is a Managed Agents agent (model, prompt, tools). The environment is a cloud sandbox whose networking allows only GitHub and
the Iris MCP address. The repository comes in as a `github_repository` resource with the minted read-only token. Nothing runs in the
homelab except the dispatcher workflow's jobs. Usage bills against the monthly API credits through the role's Console key. Managed
Agents' own scheduled deployments are not used: the scheduler and events decide when runs start.

## What happens to existing work

- Plan-billed scheduled tasks "agent reviewer" and "agent worker" (22 Nov 2026): interim only, switched off when the dispatcher runs.
- Pod follow-ups: token minting moves into the dispatcher; the CronJob, the pod Iris sign-in and the image build are not needed.
- Reviewer on the pod: its tool-set idea becomes the Managed Agents tool configuration; the pod pieces stop.
- Managed Agents test: kept, without the personal token. The first test is a session started by hand with a token minted by
  the dispatcher's token step.
- The headless runner and scheduled coordinator designs are marked superseded once this is approved.
- Scheduled-task prompts: the coder and pr-reviewer tasks hold only a fixed bootstrap,
  [coder.bootstrap.md](../../profiles/routines/coder.bootstrap.md) and
  [pr-reviewer.bootstrap.md](../../profiles/routines/pr-reviewer.bootstrap.md), which clones this repo at `main` and follows
  [profiles/routines/coder.md](../../profiles/routines/coder.md) or [pr-reviewer.md](../../profiles/routines/pr-reviewer.md).
  A merge to `main` is the deploy, and each run names the commit it read (`instructions: skills@<sha>`). A planned change moves the
  reviewer to the API, reading the same file.

## Open (for Michael)

1. Dispatcher and receiver host (reopened 8:49 AM Mountain; was: the homelab runner, decided 7:51 AM). Michael prefers cloud systems and does not want
   the dispatcher locked to the homelab runner, which has been problematic. Options: a GitHub-hosted runner (needs another way to reach
   Vault) or the Anthropic side; AWS possibly later with Nexus. The receiver (part 2) needs a public address, which favours a cloud host. Open until he picks. Coders stay on scheduled tasks started on call
   (one ticket or PR per run) while everything is tested there; roles move to Managed Agents only after that testing.

## Decided (Michael, 22 Nov 2026)

<!-- md-structure: ignore -->
2. Cap (7:51 AM): one item at a time while testing, so a bad run cannot burn the monthly credits in a day. Raised only on his approval.
3. Notes, lease and start (7:55 AM): agents write their own notes on the ticket and hold a lease with a heartbeat (part 3), and runs are
   started per ticket by webhook, with a simple scheduler handing out work (part 2).
4. One agent per role, never one per repository; access is granted per call (Michael, 22 Nov 2026, 8:45 AM Mountain). The
   dispatcher mints each run's credentials for the one repository and permissions that run needs, and the agent definition holds
   none. Claude scheduled tasks cannot take a per-call credential: their reach is fixed when the task is made (its repositories,
   connectors and Michael's GitHub connection), and choosing one repository only limits what is cloned, not what `gh` can read.
   So scheduled tasks stay for testing and for jobs where Michael accepts that broader reach; production roles run through the
   dispatcher on Managed Agents, whose sessions take their repository and token when created.

## Not in this design

Self-repair checks, skill backtesting and evals, auto-merge of low-risk pull requests. Each is a later ticket once runs are steady.
