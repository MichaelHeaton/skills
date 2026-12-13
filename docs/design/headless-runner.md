# Design: running the agent roles headless on the monthly API credits

Status: draft for the owner's review. Nothing here is built or switched on, and no scheduled task is moved. Related: [scheduled-coordinator.md](scheduled-coordinator.md), the agent gateway LLM route, the Anthropic key in Vault.

## Purpose

Today's coordinator, groomer and coder runs are Claude Code cloud scheduled tasks. They draw on the plan's weekly limit and are not covered by the monthly API credits. This design runs the same roles, with the same role and rules files, as `claude -p` processes on a homelab host, signed in only with an API key, so the usage bills as Agent SDK usage against the credits. Only the runtime changes. Roles, rules, the Iris access, the App-only commit path and the cap of 1 are unchanged.

## The credit terms, and how each design point stays inside them

Source: support article 17154008 (read 21 Nov 2026). The terms that matter:

| Term | What it means for this design |
| --- | --- |
| Credits cover the Messages API, Managed Agents and the Agent SDK. | Every call is a Messages API call made by `claude -p` or the SDK. |
| `claude -p` is covered only "when you run them yourself with an API key from your linked Console organization". Signed in with the plan instead, it draws on plan limits. | The runner is never signed in to a plan. Each run gets an empty config directory (so no stored login can exist) and unsets any OAuth token. Only an API key path is configured (point 2). |
| Runs started by the Claude Code GitHub Action, an IDE extension or the desktop app are Claude Code usage, not covered, "even with `-p`". | No GitHub Action and no `claude-code-action`. The process is started by a host timer or a person on the host (point 6). Whether a plain `claude -p` step inside a workflow counts as excluded is unclear, so no workflow starts a run. |
| Interactive Claude Code, extra usage, Bedrock, Vertex and Foundry are not covered. | None of these are used. The existing cloud scheduled tasks stay interactive-class and are retired only after the proof. |
| Credits go to one linked Console organization and are shared by every key in it. | The key must be a key of that organization. This is the owner's check; until it is done, usage may bill elsewhere, so the coordinator and groomer are not moved. |
| Credits expire each cycle; when they run out, requests stop unless the organization has purchased credits or auto-reload. | The wrapper caps each run's spend (`--max-budget-usd`), the cap of 1 limits concurrency, and a failed call stops the run with a comment. The owner decides whether to turn on auto-reload. |

## The eight points

### 1. Runtime and where it runs

`claude -p` (the Claude Code CLI in print mode), started by `scripts/run-headless-role.sh`. The Agent SDK is the later option if the wrapper outgrows a shell script; the billing rule is the same. Where the process runs is an open choice for the owner, set out below. Runner setup is a code ticket in the homelab infrastructure repository; this repository holds only the wrapper. Nothing is installed by hand and no one signs `claude` in on any host.

#### Open choice: the GPU01 host or a Kubernetes Job

The 20 Nov preflight found the GPU01 host has `git` and `jq` but no `claude` CLI and no `vault` CLI. Two ways to run the wrapper:

| | A. On the k3s-gpu01 host | B. As a Kubernetes Job on k3s |
| --- | --- | --- |
| How it starts | systemd timer or cron on the host | A CronJob for the coordinator; a Job per ticket for coder runs |
| Install | The CLI, `vault`, the wrapper and a timer, all added by configuration management on a node that also runs other workloads | One image carrying `claude`, `jq`, `git` and the wrapper; the node stays clean |
| Key (direct mode) | `vault` CLI and a login on the host, so the host holds a Vault credential | An ExternalSecret reads the Vault path and mounts it as a file (`ANTHROPIC_API_KEY_FILE`), as the gateway already gets its key; no Vault credential on the node |
| Isolation per run | A private directory and an empty config directory, but the same OS user, network and other processes | A new pod per run: own filesystem, own network policy limiting egress to the git host, the gateway and the Anthropic API, and a service account with no cluster rights |
| Billing guard | Needs a check that no plan login ever appears in a home directory | A fresh pod has no home directory login by construction |
| Debugging | Simplest: SSH in and rerun | Logs through the cluster's log pipeline; rerun by creating a Job |
| Cost to build | Lower at first | An image build and pin, a CronJob, a NetworkPolicy and an ExternalSecret |
| Concurrency cap of 1 | The timer plus a lock file | `concurrencyPolicy: Forbid` on the CronJob |

**Recommendation: B, the Job.** It keeps the node clean, matches how the gateway gets its key, and gives per-run isolation for free, which is the property the proof must show. Its cost is one image pipeline. Choose A only if debugging speed matters more than isolation during the first runs. Either way the wrapper is the same; the only difference is how `ANTHROPIC_API_KEY_FILE` or `VAULT_KEY_CMD` is supplied.


### 2. The key

The API key is read from Vault `homelab/anthropic/api-key`, field `api_key`. There are two modes:

- **Gateway mode (default).** The runner never sees the Anthropic key. It gets a short-lived sign-in token and sends it as a Bearer token; the gateway's Anthropic route adds the Console key from Vault itself. Usage then reports against the credit-linked organization only if the key in Vault belongs to it.
- **Direct mode (fallback).** The wrapper reads the key from Vault at the start of the run (`VAULT_KEY_CMD`), puts it in the child process environment only, and the process ends with the run.

In both modes the secret is never put in an argument list, never echoed, shell tracing is off, and the transcript stays in a private directory that is deleted on exit. Only the result text and the usage figures are printed. The key value is never read by an agent session, a ticket or this repository.

### 3. Through the agent gateway

In gateway mode `ANTHROPIC_BASE_URL` points at the gateway and the request carries `x-llm-provider: anthropic`, so it takes the Anthropic route and the gateway logs show route, status and caller next to LibreChat. The agent's Iris access goes through the gateway's single MCP endpoint with the same token. Direct mode is the fallback if the route is down.

Open and unverified:

- **Wire format: not confirmed, and the evidence says no.** The `llm-anthropic` route is an `ai` backend with the Anthropic provider and a `/v1` path prefix, with no setting that maps `/v1/messages` to a native pass-through. The gateway's access log (Loki, 18 and 19 Nov) shows the route only ever served `/v1/chat/completions`, which the gateway translates to the Anthropic API; no `/v1/messages` request has reached it. `claude -p` sends `/v1/messages`, so it should not be assumed to work. Making it work probably means a route setting for native Messages requests, to be checked against the schema of the pinned gateway version in a code ticket. Until then, the proof uses direct mode, and the gateway is added when it is shown to pass `/v1/messages` through.
- **Headless sign-in.** An interactive sign-in does not work on a timer. The runner needs a non-interactive way to get a token (a service account or client credentials in the identity provider). This is a follow-up ticket; until it exists the proof runs in direct mode or with a token the owner supplies.
- **Per-user metrics.** Token metrics per user and model are not built, so per-run use shows in access logs and in the run's own output until they are.

### 4. Roles unchanged

The wrapper loads `roles/<role>.md` and `rules/coordinator-agent-rules.md` from this repository at a pinned commit (`--skills-sha`) and appends them to the system prompt. The run records that commit as the role version, in the prompt and in the telemetry labels, as the coordinator's claim comments do. The agent is given a ticket reference and nothing else.

### 5. Isolation per repository

Each run gets a new private directory (mode 0700) holding two checkouts and nothing else: the one repository the ticket names, as the working copy, and this repository, read only, for the role files. The wrapper clones each with a read-only token scoped to that single repository (`REPO_TOKEN_CMD`, minted per run and discarded), then removes the working copy's remote, so the agent holds no push credential. The MCP configuration is generated per run and `--strict-mcp-config` stops any other server loading. No `add_repo` tool exists outside claude.ai, which closes the gap found on 16 Nov.

Pull requests are unchanged: the agent leaves its work for the App-only path (rule 4 of the rules file). In the first version the agent does not push or dispatch anything; the push to a `claude/<slug>` branch and the Agent Author PR dispatch are wrapper steps added in a later ticket, with a dispatch-only credential. Scope is hard-coded to `DEMO-*` tickets and the sandbox repository, the same as rule 1, and the wrapper refuses anything else before it reads a secret. Role `pr-reviewer` has its own scope ([below](#role-pr-reviewer-lab-1632)).

Residual risk, stated plainly: in gateway mode the sign-in token is in the agent process environment, so an agent that runs `env` could read it. It is short-lived and scoped to the gateway, but this is weaker than the cloud environment. A follow-up should move the model call behind a local proxy that holds the token, so the agent process holds none.

### 6. Trigger

First: a systemd timer or cron entry on the host that runs the coordinator hourly with a cap of 1, a person on the host for the proof, nothing from GitHub. Later: n8n or Nexus Workflows calling the same wrapper on a ticket event. The wrapper takes a ticket and a role, so a timer and a trigger start it the same way. Only the wrapper starts `claude`; it is never started by a workflow.

### 7. Telemetry

The Agent Terrarium OTel settings are sourced from a file on the host (`TERRARIUM_OTEL_ENV`), never stored here. The wrapper adds `agent.role`, `agent.ticket`, `agent.skills_version` and `agent.run_id` as resource attributes, so Loki and Prometheus can be filtered by role, ticket and version.

### 8. Kill switch

`PAUSE_CHECK_CMD` is required and runs first, before any clone or secret read. It exits non-zero when the `coordinator-paused` label is set on the kill-switch ticket (see [the decision](../decisions/kill-switch.md)) (or when it cannot tell), and the wrapper then stops with exit 3 and starts nothing. The runner has not moved to the current switch yet: its configured check still reads the previous switch ticket, so until it moves, pausing runs started here needs the old label as well. The role also reads the label itself (rule 2) before opening anything. The host timer can also be disabled. Both stop new runs within one run.

## Role pr-reviewer

The reviewer moves from the claude.ai routine to this wrapper so reviews bill against the API key, not the plan.
The homelab-infra Job renderer (`scripts/headless-runner-job.sh --role pr-reviewer`) already
passes `--pr`, `--tool-set` and `--allow-repo`; the wrapper now takes them, for this role only:

- `--pr N`, or `--pr owner/name#N@<sha>` (the n8n event form). The wrapper fetches `pull/N/head` with the same
  one-repo read token, checks it out, then removes the remote. When `@<sha>` is given and the head has moved, it
  exits 0 without a model call: the newer push has its own review.
- `--tool-set FILE`: JSON with `"role": "pr-reviewer"`, an `allow` list and a `deny` list of tool names (the
  Job mounts homelab-infra's `runner/tool-set-pr-reviewer.json`). They become `--allowedTools` and
  `--disallowedTools` (after `WebFetch` and `WebSearch`), with permission mode `default`, so anything not allowed is
  refused. A malformed file stops the run (exit 2).
- `--allow-repo owner/name`: confirms the one repository the run reads. It must equal the run's repository and never
  widens scope past the reviewer list.
- **Scope.** The reviewer repositories, named owner/name: the same list `profiles/routines/pr-reviewer.md` names
  (the MichaelHeaton repositories homelab-infra, iris, nexus, skills, platform-bootstrap, agent-terrarium,
  nexus-sandbox, agentic-workspace, homelab-dispatch, nexus-infra, nexus-edge, harness-mods, my-workbench and
  minecraft-modpack-cp-verdant, and SpecterRealm/minecraft-packforge), instead of `DEMO-*` and the sandbox. A test fails if the two lists drift apart. `--ticket` is optional
  and can be any space, since the reviewer finds the ticket from the PR. Every other role keeps the `DEMO-*` and
  sandbox fence of rule 1: that fence is the coordinator's and test roles' proof-run limit, and is unchanged.
- **Prompt.** The fenced text block of `profiles/routines/pr-reviewer.md` at the pinned skills commit, read from the
  run's skills checkout (never a copy), followed by a `<routine-fire-payload>` holding `owner/name#N@<head sha>`.
  No role file and no coordinator rules are appended for this role.
- **Key failures are loud.** No key configured, an unreadable or empty key file, or a failing `VAULT_KEY_CMD` stops
  the run with exit 1 and a message ending "nothing posted", before any model call. A key the API rejects
  (an authentication error in the result or stderr of a failed run with zero output tokens) ends the run with exit 5
  and "the API key was rejected"; with no model output, nothing is posted. A failed run that produced output keeps
  claude's own exit code even if its text mentions an auth error, since it may have posted before it failed.
- **Usage per run.** After every model run the wrapper prints one fixed line, which the launcher reads and
  writes to the Iris effort entry: `run-headless-role: usage run=<id> role=<role> ticket=<ref|-> pr=<owner/name#N|->
  tokens_in=<n> tokens_out=<n> cost_usd=<x>`. `tokens_in` is `input_tokens + cache_creation_input_tokens +
  cache_read_input_tokens` from the JSON result; `cost_usd` is its `total_cost_usd`. The wrapper writes no Iris
  entry itself; only the model reaches Iris, and only in the API reviewer mode below.

### API reviewer: Iris, reviewer-post and the tool set

The homelab-infra reviewer Job (homelab-infra#3483) sets `IRIS_MCP_URL`, `IRIS_TOKEN_CMD`,
`REVIEW_POST_URL` and `REVIEW_POST_TOKEN_FILE`. In direct mode, for role `pr-reviewer`, all four together switch the
run to the API reviewer; any one without the others stops the run (exit 1, "nothing posted"), since a reviewer that
can read Iris but not post, or the reverse, spends the run and leaves nothing. With none of them the run is as before
(`{mcpServers:{}}`). Gateway mode and every other role are unchanged.

- **Iris.** `mcpServers.iris` is `type: http` at `IRIS_MCP_URL` with a `headersHelper`, a per-run script that runs
  `IRIS_TOKEN_CMD` and prints `{"Authorization": "Bearer <token>"}`. No token is written to the config.
- **Token lifetime: refreshed, not capped.** The token lasts 10 minutes and the Job's deadline is 30. Claude Code runs
  the `headersHelper` on every connection, at start and on reconnect, and after a `401` or `403` on a tool call it
  re-runs the helper, reconnects and retries the call once (Claude Code MCP docs, "Use dynamic headers for custom
  authentication"). So a run past 10 minutes gets a fresh token on its next Iris call; the run is not cut to 10
  minutes. A config from `--mcp-config` is not subject to the folder-trust rule for helpers, and its helper keeps
  the environment, so `IRIS_TOKEN_CMD` works as set. Before the model call the wrapper runs the helper once; if it
  fails or prints no token the run stops with exit 1, "could not get an Iris token", and no model call.
- **Posting.** A second per-run MCP server, `review` (stdio, bash, jq and curl), has one tool, `post_review`, with
  `ticket`, `body`, `comments` and `resolve`. It POSTs `{repo, pr, commit, ticket, body, comments, resolve}` to
  `REVIEW_POST_URL` with `Authorization: Bearer <contents of REVIEW_POST_TOKEN_FILE>`; n8n checks it and dispatches PR
  Review Post. `repo`, `pr` and `commit` are fixed by the wrapper (the PR and the head it checked out), so the model
  can post only this run's review, and only once (a second call is refused after a 2xx). The token file is read inside
  the tool at call time and handed to curl on stdin, never in an argument list; it is not in the config, the prompt
  or any log line, and the tool redacts it from the answer it returns. The tool's answer is reviewer-post's HTTP
  status, so the prompt says "sent" and never claims a thread was resolved. There is no gh and no GitHub write
  credential in the pod. A small MCP tool is used rather than a shell command so the tool set can keep `Bash`
  denied.
- **PR data instead of gh.** Before the model call the wrapper reads, with the same one-repo read token and curl,
  the PR, its reviews, the check runs at the head and the review threads (GraphQL, a query only; the first 100
  threads with up to 50 comments each), into a read-only
  directory passed with `--add-dir`: `summary.json` (head, author and `description_sha256_16`, the step 2 hash),
  `pr.json`, `reviews.json`, `check-runs.json`, `review-threads.json`. GraphQL gives an App's login without the
  `[bot]` suffix that REST and the prompt use, so the wrapper adds it to each thread and comment author. If the API's head differs from the fetched
  head the run is skipped with exit 0; if any read fails it stops with exit 1 before the model call.
  `GITHUB_API_URL` overrides the API origin (tests use a local server).
- **Skills clone.** The skills clone the prompt was read from is also passed with `--add-dir` and named in the notes
  (`Skills clone (read only, the prompt's commit): <dir>`), so the reviewer reads `roles/review-finding-classes.md`
  and step 7 of `roles/pr-reviewer.md` at that commit and gives every finding a class and a fix-at. The
  tool set has no write tool, so the clone stays read only; filing class tickets waits on the same missing create and
  link tools as prevention tickets.
- **Tool set.** The prompt's API runner paragraph in `profiles/routines/pr-reviewer.md` lists the tools it uses:
  `Read`, `Glob`, `Grep`, `mcp__iris__iris_tickets_list`, `mcp__iris__iris_ticket`, `mcp__iris__iris_ticket_comment`,
  `mcp__iris__iris_ticket_log_effort`, `mcp__review__post_review`. The wrapper holds the same list
  (`REVIEWER_API_TOOLS`; a test keeps the two equal) and refuses (exit 2) a tool set that does not allow each one
  (by name, or `mcp__<server>` / `mcp__<server>__*` for a whole server) or denies any. The matching edit to
  homelab-infra `gitops/platform/headless-runner/runner/tool-set-pr-reviewer.json` goes with the cutover:
  allow those tools, keep `Bash`, `Write` and `Edit` denied. The prevention-ticket writes (create a ticket, add a
  link) are not in the list: the prompt files nothing when a tool is missing and lists the unfiled causes instead.
- **Prompt.** One paragraph of `profiles/routines/pr-reviewer.md` covers the API runner and applies only when the
  run notes say `Runner: API`; the claude.ai routine keeps its gh and add_repo steps until the cutover.
- **Dry run.** Prints `api reviewer: iris server present, post url present` (or `off`), never a URL, command or
  token.
- **Image.** The runner image needs `curl` for this mode; the wrapper stops with exit 1 if it is missing.

Tests: `python3 -m unittest scripts.tests.test_run_headless_role -v` (real git against local bare repositories and a
fake `claude`; needs bash, git and jq).

## What the proof run must show

One `coder` run on a `DEMO` ticket and `nexus-sandbox` on the runner host, then, posted as comments on the kill-switch ticket and matching 16 Nov:

- **Isolation check:** the run directory holds only the sandbox checkout and this repository; the other repositories (the memory and terrarium repositories) are refused by git and by the API; no tool can attach another repository.
- **Negative check:** a run given a ticket that fails the gate (not claimed, no repository) refuses, comments "stalled" and touches no code, branch or repository.
- **Billing check (owner):** the Console usage page of the linked organization shows the run's tokens, and the plan usage is unchanged for that run.

## Not in this design

Moving the coordinator or groomer (needs the proof and the owner's approval), real tickets and repositories, raising the cap, per-user metrics, and the runner host setup. These are follow-up tickets.
