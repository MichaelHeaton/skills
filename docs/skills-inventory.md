# Skills inventory (LAB-1521)

Taken 26 Nov 2026 (Mountain) from `main` of `MichaelHeaton/skills`, with grill-stack rows added in #40 and Pocock batches 2–4 added in #41. Last-changed dates are from `git log -1` on each file's path. This is the starting list for the skills cleanup; every flag is a proposal, and nothing here is decided until Michael reads it. It does not replace the older [ai-skills inventory](inventory/skills-inventory.md) (LAB-1324), which covers the old repository.

The repo holds two kinds of agent-facing instruction files. Both are listed, because agents load both and both go stale the same way.

- **Part A: skills.** One `skills/<name>/SKILL.md` each. There are 20 skills and 20 `SKILL.md` files.
- **Part B: roles and rules.** `roles/*.md` and `rules/*.md`, plus the one Managed Agents definition. There are 11 files (6 roles, 1 finding-class list, 1 review layout, 2 rules files, 1 agent definition).

Staleness flag: `OK` means nothing stale found by a text search for retired tools and flows (Plane, Kong, `NEXUS-1891`, sub-agent handoff, Cursor-only steps) and a read of the head of the file. `STALE` and `CHECK` say why. The bodies were not all read line by line; verdicts on `CHECK` rows need a read.

## Part A: skills (20)

| Skill | Purpose | Last changed | Flag |
| --- | --- | --- | --- |
| `skills/ask-matt` | Router over Pocock flows; lists what is imported vs deferred in this repo. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/code-review` | Two-axis review (Standards + Spec) since a fixed git point. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; Iris spec discovery. |
| `skills/codebase-design` | Deep-module vocabulary (interface, seam, depth, adapters); deepening and design-it-twice references. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/comment-check` | Sorts code comments into keep, trim, move, delete or fix-the-code, and reports each change: on the PR for a diff, as tickets for a folder cleanup. | 2026-11-30 | OK. Native skill; first pilot run on nexus `services/niam`, tuned from it; runs in the PR reviewer (`roles/pr-reviewer.md`) on every new or changed comment. |
| `skills/domain-modeling` | Active glossary and ADR discipline while designing; pairs with grill-with-docs. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…` (`provenance.yaml`, `references/provenance.md`). |
| `skills/encode-corrections` | Turns a correction or a repeated agent mistake into a design change, type, check or test instead of more instructions. | 2026-11-30 | OK. In our words, ideas from pstack `correct` and `principle-encode-lessons-in-structure` (`provenance.yaml`, `references/provenance.md`). |
| `skills/formal-verification` | Sets up or maintains a formal check on code where a bug is costly and tests rarely reach it. | 2026-11-30 | OK. Rewritten in our words from the two pstack formal-verification skills (`provenance.yaml`, `references/provenance.md`). |
| `skills/grill-me` | User-invoked grill pass (wrapper → `grilling`). | 2026-11-26 | CHECK. Repo copy is deliberately different from the claude.ai account `grill-me` (LAB-1325 X2); composable wrapper + primitive. |
| `skills/grill-with-docs` | User-invoked grill plus inline glossary/ADR updates. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/grilling` | Model-invoked interview rounds (design-tree frontier). | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; neutral ticketing grounding. |
| `skills/implement` | User-invoked build loop: ticket → tdd → code-review → commit. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; Iris tickets. |
| `skills/improve-codebase-architecture` | User-invoked scan → HTML architecture report → grill on chosen deepening candidate. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; chains to `codebase-design`, `grilling`, `domain-modeling`. |
| `skills/iris-tickets` | Files or updates Iris tickets with the correct `work_type`; friction and interrupts as `unplanned_work`. | 2026-11-26 | OK. Native skill (no `provenance.yaml`). |
| `skills/morning` | Morning brief from Iris: tickets waiting on Michael, then the shared report `due-next-30-days` (overdue first, link, Mountain due date, days left; one line when empty, another when unreadable); and, when a mail becomes a ticket, reading its PDF attachment into the ticket and attaching the file or linking the mail. | 2026-12-10 | OK. Native skill; meant to replace the stock claude.ai `morning` account skill, deployed outside this repo; eval scenarios in `evals/morning/scenarios.json` and `evals/morning/mail-attachments.json`, tests in `scripts/tests/test_skill_morning.py`. |
| `skills/retro` | User-invoked session retrospective → environment improvements via writing-for-agents. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/setup-matt-pocock-skills` | One-time scaffold: Iris tracker docs, domain layout, AGENTS block. | 2026-11-26 | CHECK. Adapted for Iris + `docs/design/` — read `references/adaptation.md`. |
| `skills/teach` | User-invoked multi-session teaching workspace (lessons, learning records, mission). | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/tdd` | Fixes a bug test-first: failing test, watch it fail, then fix. Only when asked or when the test path is cheap. | 2026-11-22 | OK. Imported from `cursor/plugins` at a pinned SHA (`provenance.yaml`, 2026-11-21); the Cursor origin is provenance, not a stale instruction. |
| `skills/update-risk-evaluation` | Evaluates one pending update (current to target version): what changes, mitigations, risk rating with reasons and a cook time worked out from `config.json`, posted as one ticket comment. | 2026-12-06 | OK. Native skill; `scripts/update_eval.py` computes the same cook time and checks the comment's fields, for people and tests; tests in `scripts/tests/test_skill_update_risk_evaluation.py`. |
| `skills/writing-for-agents` | Writing style for skills, AGENTS.md, and agent-facing docs. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |

Notes for the cleanup:

- Skills added 21–22 Nov had no time to go stale before this update; grill stack and `iris-tickets` landed 26 Nov. The skills that drifted while Michael used Cursor are the roughly 120 in `ai-skills`, which are not in this repo yet (migration is LAB-1326). The real cleanup list is that older inventory, re-run with the same flags once those skills land here.
- Adapted skills with substantial changes carry `provenance.yaml` and, where the adaptation is non-trivial, `references/provenance.md` (today: formal-verification, encode-corrections, grill stack, LAB-1549 Pocock imports including batch-4 implement loop). `setup-matt-pocock-skills` also has `references/adaptation.md`. `tdd` has `provenance.yaml` only.

## Part B: roles, rules and agent definitions (11)

| File | Purpose | Last changed | Flag |
| --- | --- | --- | --- |
| `roles/coder.md` | Builds one groomed code ticket into one PR. | 2026-12-10 | OK. LAB-1612: patch mode, workflow files allowed, resume rule, Chesterton's fence. LAB-1727: self-review against the PR reviewer's standard (by reference) before every Agent Author PR call. LAB-1441: a step only a person can do becomes a Hand step ticket (section Hand steps), not PR text or a wait. The claim comment still belongs to the coordinator here; the routine prompt has the coder write it (`profiles/routines/coder.md`). LAB-1748: a failing Woodpecker check's log is read with the connector's `woodpecker_step_log`; GitHub Actions keeps `gh run view --log-failed`. SKILLS-102: with no shell file to pass, the patch goes as Agent Author PR's plain diff (`make_agent_patch.py --plain`), never hand-typed base64. |
| `roles/groomer.md` | Checks one ticket against the grooming rules and makes it agent-ready or sets one exact wait. | 2026-11-21 | CHECK. Refers to "the coordinator" starting and claiming (step 8) and to the scheduled-coordinator design, which the dispatcher (n8n) has since replaced. Inherits the old kill switch through the rules file. |
| `roles/pr-fixer.md` | Fixes review comments and failing checks on one open draft PR. | 2026-11-21 | STALE. Step 3 and step 7 describe scratch-branch push and re-dispatch, not patch mode against the PR head with `replies.json`. Inherits the old kill switch. LAB-1441 added the Hand steps section (same text as the coder's); the rest is still stale. |
| `roles/pr-reviewer.md` | Reviews one open agent PR against `REVIEW.md` and its ticket and posts one review with a verdict. | 2026-12-06 | OK. LAB-1612: layout and `ready to merge` as PR Review Post runs them, state set by the verdict, severity tags from REVIEW.md, Chesterton's fence. LAB-1660: a prevention ticket per finding cause, naming the check that would have caught it. LAB-1617: step 5 links to `roles/pr-review-layout.md` for the layout. LAB-1616: Door and Blast radius line under the TL;DR; an unmitigated one-way door is Important. LAB-1619: every finding names its Source (a rule, a ticket criterion or judgement). LAB-1748: a failing Woodpecker check's log is read with `woodpecker_step_log` on the `Homelab_daily` connector and quoted in the finding. |
| `roles/pr-review-layout.md` | The PR review body layout, icon key and severity row prefixes, with a machine-readable block; the source for the reviewer and PR Review Post (LAB-1617). LAB-1616: the Door and Blast radius line, mapped to Iris `risk_recovery`. | 2026-12-02 | OK. Checked by `scripts/tests/test_pr_review_layout.py` and `scripts/tests/test_pr_review_source.py`. LAB-1619: Findings table has a Source column. PR Review Post does not read it yet (homelab-infra follow-on). |
| `roles/qa.md` | Verifies one deployed ticket against each criterion's verify step and moves it on or sends it back. | 2026-11-23 | CHECK. Says a failed lease is a stop "until LAB-1445"; the agent identity work has landed, so the sentence is probably out of date. |
| `roles/review-finding-classes.md` | The fixed list of finding classes and fix-at values the reviewer uses (LAB-1474); the live routine prompt `profiles/routines/pr-reviewer.md` reads it by reference (SKILLS-78). | 2026-11-24 | OK. This is the signal source for the value measure in the design note. |
| `roles/update-evaluator.md` | Evaluates one pending-update ticket with the update-risk-evaluation skill and posts one comment; tools are web fetch, ticket read and ticket comment only. | 2026-12-06 | OK. Not started by the dispatcher yet. |
| `rules/standing-rules.md` | How work is done by every person, agent and session; each line names what enforces it. | 2026-12-06 | OK |
| `rules/coordinator-agent-rules.md` | The 15 rules every coordinator-started agent carries. | 2026-11-28 | STALE. Rule 1 limits scope to the `DEMO` space and `nexus-sandbox`; rule 2 reads the kill switch on NEXUS-1891 (the dispatcher now reads LAB-1468; other readers still read NEXUS-1891); rule 7 says Iris one call at a time, no retries; the opening names the coordinator (NEXUS-1891) as the starter. Every role inherits it. |
| `profiles/managed-agents/agents/pr-reviewer.md` | The Managed Agents definition of the PR reviewer: model, tools, no web access. | 2026-12-02 | OK. LAB-1612: same layout, verdict and tags as the role. LAB-1660: prevention tickets as in the role. LAB-1617: reads the layout from `roles/pr-review-layout.md`. LAB-1616: the Door line and the one-way door rule. LAB-1619: a Source on every finding and line comment. |

## What the flags say

- Every STALE row traces to two retired facts: the old kill switch (NEXUS-1891; the dispatcher now reads LAB-1468, other readers still read NEXUS-1891) and the scratch-branch dispatch flow (replaced by patch mode). Fixing `rules/coordinator-agent-rules.md` first removes most of the drift in the roles, because each role says it applies those rules in full.
- No file mentions Plane or Kong. The sub-agent handoff flow is not in any file here; the closest is the coordinator-starts-everything model in the rules and the groomer.
- This inventory was produced by one agent in one run. Per the loop in the [design note](design/skill-usage-and-improvement.md), a different agent should check the flags before any file is retired.
