# Skill usage and improvement

Status: proposal for Michael's review. Nothing here is decided until Michael reads it. Nothing is built. Written 25 Nov 2026 (Mountain).

## Why

Skills drift (they went stale for about two months while Michael worked in Cursor), and past a point more skills cost context, conflict with each other and go stale. The test for keeping a skill: it is **used often**, it **changes what the agent does**, and it **would be missed if deleted**. This note says how to measure those three things from what the system already records, and how to turn the result into fixes without any agent grading its own work.

The companion [inventory](../skills-inventory.md) is the starting list: 4 skills and 8 role, rule and agent files today, with the oldest and most-inherited file (`rules/coordinator-agent-rules.md`) flagged stale.

## What exists today

- Agents load a role file by commit SHA of `main`; the coder role says every claim comment records that SHA. So **role and rule versions are already logged**, in the claim comment.
- Iris holds, per ticket: criteria ticked, status moves, comments, links, PR links, effort entries (minutes, tokens in and out, note), waits, leases with `run_id`.
- The reviewer posts one review per PR with a verdict and classifies each finding using the fixed list in [review-finding-classes](../../roles/review-finding-classes.md).
- Skills (`skills/*/SKILL.md`) have no version in frontmatter. A skill's version is the SHA of the repo it was loaded from, the same rule as roles. Gateway-served skills are the exception: they carry a whole-number `version` ([decision](../decisions/gateway-skill-front-matter.md)).
- Nothing records that a skill was loaded. That is the gap.

## 1. Logging a skill invocation

The record: `skill`, `version` (repo SHA), `role`, `ticket` ref, `run_id` (the lease run id, which is the session id), `time`.

| Option | How | For | Against |
| --- | --- | --- | --- |
| A. Hook on skill load | A Claude Code hook fires when the Skill tool loads a skill and writes the record. | Cannot be forgotten or skipped by the agent. Exact time and name. No change to any skill. | Needs a hook in every runner (cloud routines, headless runner, laptop). Cloud routines may not allow custom hooks; unverified. The hook does not know the ticket ref unless it reads it from the run payload or environment. |
| B. A line each skill tells the agent to log | Each skill ends with "log that you used this skill" via an Iris call. | Works anywhere an agent can call Iris. Carries the ticket ref for free. | Agents skip it, and it costs a call and context in every skill. It edits every skill, which fights the cleanup. The skill logs itself, so a skill nobody follows still logs. |
| C. Read run transcripts afterwards | A batch job scans session transcripts for Skill tool calls and for reads of role files. | No change to skills or runners. Covers history. Sees what the agent really loaded, not what it was told to log. | Needs transcript access, which is unverified for cloud sessions, and the transcript format is not a stable interface. Latency; the join to the ticket is by `run_id`. |

Where it lands: **Iris effort entries are the wrong place** (they are minutes and tokens, free text note). **Comments are noisy** (rule 12: quiet by default). A small table is the right shape because the question is a count by skill and a join by ticket. Recommended: one append-only table `skill_invocations(skill, version, role, ticket, run_id, at)` in Iris, written through one narrow append-only tool, no read, under a runner identity (not the coder profile): the hook fires for every role, and reviewer and groomer runs hold no lease, so a coder-profile lease check does not fit. The exact identity is an open point. Loki is a fallback if Iris will not take a table: it already receives logs, answers counts well, and cannot join to criteria or PR outcomes without a second system.

**Recommendation: A, with C as the audit.** The hook is the only option the agent cannot skip or forget; it is the number to trust. Run C weekly on a sample to check the hook's count, and where the hook is not available (cloud routines) fall back to C alone for those runs. Do not use B: it is the least reliable and it changes every skill. Roles and rules are logged with the claim comment already; add the SHA of each skill loaded to that comment as a cheap interim step.

## 2. Judging whether a session that used a skill went well

One session is a noisy sample. The measure is a comparison across many sessions of the same role and ticket kind, with and without the skill. Use signals Iris and GitHub already hold:

| Signal | Source | Good | Caveat |
| --- | --- | --- | --- |
| Criteria ticked with evidence | Iris criteria and comments | All ticked, none later unticked | Depends on the ticket's own quality. |
| PR merged without bounce-backs | GitHub, Iris `pr_state` | Merged after the first review | Merge is a person's decision; delay is not the skill's fault. |
| Review findings per PR, by class | pr-reviewer review, using the fixed finding classes | Fewer findings, none in the class the skill targets | Best signal: a skill that exists to prevent `missing-test` should show fewer of them. |
| Coder rounds used | Count of fix rounds per PR | Zero or one | A hard ticket is not a bad skill. |
| Tokens and minutes | Iris effort entries | Lower than the same ticket kind without the skill | Estimate noise is large; compare medians, not single runs. |
| QA pass or bounce | QA role's move or new criterion | Passes first time | Lags the PR by days. |

Rules for reading them:

- Compare within a ticket kind and role. A coder session on a docs ticket and on a Terraform ticket are not comparable.
- Prefer one targeted signal per skill (the finding class it exists to prevent) over a blended score. A blended "went well" number invites tuning to the number.
- A session counts as "used the skill" only from the log in section 1, never from the agent's own comment.
- "Would be missed if deleted" cannot be read from logs. The only evidence is a controlled run: the same ticket fixtures with and without the skill, on the same model. Use the DEMO fixtures and the experiment method already in the [skill-writing guide](skill-writing-guide.md) (strict versus goal-first runs). Run it only for skills that are used often but show no signal difference.
- Need volume before judging: not before roughly 20 sessions per skill. With about 4 skills and a handful of runs a day, expect weeks for the common ones and never for the rare ones; rare skills are judged by a person.

## 3. Gating: retire or merge automatically, or report

**Recommendation: report, never act.** A retirement is outward-facing and hard to undo (other repos and the Mac may load the skill), and the evidence is thin and confounded (section 2). A weekly report to Michael, produced by a scheduled agent, lists per skill: invocations, sessions, the targeted-signal comparison, last-changed date, staleness flag, and one proposed action (keep, fix, merge into X, retire). Michael decides; each decision becomes a ticket. A skill with zero invocations for 60 days and a staleness flag is proposed for retirement, with the usage query attached, so the decision takes a minute.

Automatic action is acceptable only for the reversible half: opening a draft PR that deletes or merges a skill, which Michael merges or closes like any other PR. Nothing is deleted without a merge by a person.

## 4. The improvement loop

Three roles, three different agents, and no agent grades its own work.

1. **Finder.** Any agent that hits a problem with a skill (wrong step, retired tool, contradiction with another skill, a command that fails) files a backlog ticket in the `skills` repo, labeled `skills`, linking its own ticket and naming the skill, the SHA it loaded and the exact line. This is rule 11 (friction gets its own ticket). It does not fix the skill and does not say whether the skill is "bad".
2. **Fixer.** A different agent (the coder role) takes the ticket once groomed, edits the skill, and opens a draft PR through Agent Author PR. The run that finds a problem is never the run that fixes it.
3. **Tester.** A separate step, not the finder and not the fixer, runs the changed skill against DEMO fixtures before merge, on the models the skill will use, using the guide's experiment method. It posts pass or fail with output on the PR. The PR reviewer still reviews. Michael merges.

Guards: the finder's ticket cannot be closed by the finder; the fixer cannot tick the tester's criterion; a skill change that fails the fixture run goes back to the fixer, with the failing run attached. The weekly report in section 3 feeds step 1 for skills that nobody has complained about but nobody uses.

## Recommendation

1. Log with a load hook (A) into an append-only Iris table, audited by a weekly transcript sample (C). Skip B.
2. Judge value by one targeted signal per skill, comparing like tickets; use fixture runs for "would be missed"; do not blend into one score.
3. Report weekly to Michael; never retire automatically. Automation stops at a draft PR.
4. Run the finder, fixer, tester loop with three separate agents.
5. Start the cleanup now, without waiting for data: fix `rules/coordinator-agent-rules.md` and the roles it flags, because they are loaded on every run and their retired kill switch and PR flow are the largest known drift.

## Open points for Michael

- Whether the Iris table is acceptable (a schema change in the Iris repo), or Loki is preferred.
- Whether cloud routines can run a load hook. Unverified; the first follow-up checks it.
- Which identity the hook writes as: a runner identity with an append-only, no-read tool; hooks fire for roles that hold no lease.
- Who the tester is: a new role, or the QA role extended to skill changes.

## Follow-up code tickets (one repository each, backlog, not approved)

| Repo | Ticket | Summary |
| --- | --- | --- |
| skills | Update stale rules and roles | Move the remaining readers of the old kill-switch label to the current one (the dispatcher already reads it; until the headless runner and these rules move, pausing everything needs both labels, so do not retire the old one early); drop the DEMO scope fence if Michael agrees; move the coder to patch mode; fix the claim-comment ownership; recheck groomer, pr-reviewer and qa. |
| iris | Skill invocation log | Append-only `skill_invocations` table and one narrow append-only write tool for a runner identity (not the coder profile); counts by skill and join by ticket. |
| homelab-infra | Skill-load hook and weekly report | Hook that writes the record on skill load where runners allow it; scheduled weekly report to Michael per section 3; check whether cloud routines can run the hook. |
| skills | Skill tester step | Fixture-run script and the criteria for the tester, using the writing guide's method. |

The tickets are filed in backlog.
