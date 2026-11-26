# Skills inventory (LAB-1521)

Taken 26 Nov 2026 (Mountain) from `main` of `MichaelHeaton/skills`, with grill-stack rows added in #40 and Pocock batches 2–4 on open #41. Last-changed dates are from `git log -1` on each file's path. This is the starting list for the skills cleanup; every flag is a proposal, and nothing here is decided until Michael reads it. It does not replace the older [ai-skills inventory](inventory/skills-inventory.md) (LAB-1324), which covers the old repository.

The repo holds two kinds of agent-facing instruction files. Both are listed, because agents load both and both go stale the same way.

- **Part A: skills.** One `skills/<name>/SKILL.md` each. There are 18 skills and 18 `SKILL.md` files.
- **Part B: roles and rules.** `roles/*.md` and `rules/*.md`, plus the one Managed Agents definition. There are 8 files (5 roles, 1 finding-class list, 1 rules file, 1 agent definition).

Staleness flag: `OK` means nothing stale found by a text search for retired tools and flows (Plane, Kong, `NEXUS-1891`, sub-agent handoff, Cursor-only steps) and a read of the head of the file. `STALE` and `CHECK` say why. The bodies were not all read line by line; verdicts on `CHECK` rows need a read.

## Part A: skills (18)

| Skill | Purpose | Last changed | Flag |
| --- | --- | --- | --- |
| `skills/ask-matt` | Router over Pocock flows; lists what is imported vs deferred in this repo. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/code-review` | Two-axis review (Standards + Spec) since a fixed git point. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; Iris spec discovery. |
| `skills/codebase-design` | Deep-module vocabulary (interface, seam, depth, adapters); deepening and design-it-twice references. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/create-formal-verification-skill` | Generates a project-local skill that formally verifies the code where a bug costs most and tests reach least. | 2026-11-22 | OK |
| `skills/maintain-formal-verification-skill` | Brings a project's formal verification back in line with the code after changes, and says whether a failure is drift or a bug. | 2026-11-22 | OK |
| `skills/domain-modeling` | Active glossary and ADR discipline while designing; pairs with grill-with-docs. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…` (`provenance.yaml`, `references/provenance.md`). |
| `skills/grill-me` | User-invoked grill pass (wrapper → `grilling`). | 2026-11-26 | CHECK. Repo copy is deliberately different from the claude.ai account `grill-me` (LAB-1325 X2); composable wrapper + primitive. |
| `skills/grill-with-docs` | User-invoked grill plus inline glossary/ADR updates. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/grilling` | Model-invoked interview rounds (design-tree frontier). | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; neutral ticketing grounding. |
| `skills/implement` | User-invoked build loop: ticket → tdd → code-review → commit. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; Iris tickets. |
| `skills/improve-codebase-architecture` | User-invoked scan → HTML architecture report → grill on chosen deepening candidate. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`; chains to `codebase-design`, `grilling`, `domain-modeling`. |
| `skills/iris-tickets` | Files or updates Iris tickets with the correct `work_type`; friction and interrupts as `unplanned_work`. | 2026-11-26 | OK. Native skill (no `provenance.yaml`). |
| `skills/retro` | User-invoked session retrospective → environment improvements via writing-for-agents. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/setup-matt-pocock-skills` | One-time scaffold: Iris tracker docs, domain layout, AGENTS block. | 2026-11-26 | CHECK. Adapted for Iris + `docs/design/` — read `references/adaptation.md`. |
| `skills/statechart` | Checks a TLA+ model of a state-moving system and draws it as a Mermaid statechart, with the shortest path to each rule-breaking state. | 2026-11-22 | OK |
| `skills/teach` | User-invoked multi-session teaching workspace (lessons, learning records, mission). | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |
| `skills/tdd` | Fixes a bug test-first: failing test, watch it fail, then fix. Only when asked or when the test path is cheap. | 2026-11-22 | OK. Imported from `cursor/plugins` at a pinned SHA (`provenance.yaml`, 2026-11-21); the Cursor origin is provenance, not a stale instruction. |
| `skills/writing-for-agents` | Writing style for skills, AGENTS.md, and agent-facing docs. | 2026-11-26 | OK. Adapted from mattpocock/skills @ `6f7f783…`. |

Notes for the cleanup:

- Skills added 21–22 Nov had no time to go stale before this update; grill stack and `iris-tickets` landed 26 Nov. The skills that drifted while Michael used Cursor are the roughly 120 in `ai-skills`, which are not in this repo yet (migration is LAB-1326). The real cleanup list is that older inventory, re-run with the same flags once those skills land here.
- Adapted skills with substantial changes carry `provenance.yaml` and, where the adaptation is non-trivial, `references/provenance.md` (today: formal-verification pair, grill stack, LAB-1549 Pocock imports including batch-4 implement loop). `setup-matt-pocock-skills` also has `references/adaptation.md`. `statechart` and `tdd` have `provenance.yaml` only.

## Part B: roles, rules and agent definitions (8)

| File | Purpose | Last changed | Flag |
| --- | --- | --- | --- |
| `roles/coder.md` | Builds one groomed code ticket into one draft PR. | 2026-11-23 | STALE. Step 3 says the coordinator writes the claim comment and the coder must not; the current run prompt has the coder write `claim: coder, run <time>`. Step 7 says push a scratch branch and dispatch Agent Author PR; the current flow is patch mode (`patch.b64`, `replies.json`), with workflow-file and executable-file refusals (LAB-1372). Step 2 reads the kill switch on NEXUS-1891 via rule 2. |
| `roles/groomer.md` | Checks one ticket against the grooming rules and makes it agent-ready or sets one exact wait. | 2026-11-21 | CHECK. Refers to "the coordinator" starting and claiming (step 8) and to the scheduled-coordinator design, which the dispatcher (n8n) has since replaced. Inherits the old kill switch through the rules file. |
| `roles/pr-fixer.md` | Fixes review comments and failing checks on one open draft PR. | 2026-11-21 | STALE. Step 3 and step 7 describe scratch-branch push and re-dispatch, not patch mode against the PR head with `replies.json`. Inherits the old kill switch. |
| `roles/pr-reviewer.md` | Reviews one open agent PR against `REVIEW.md` and its ticket and posts one review with a verdict. | 2026-11-24 | CHECK. Recent, and tied to the finding classes. Line 44 describes how agent PRs are made (scratch branch); check against patch mode. |
| `roles/qa.md` | Verifies one deployed ticket against each criterion's verify step and moves it on or sends it back. | 2026-11-23 | CHECK. Says a failed lease is a stop "until LAB-1445"; the agent identity work has landed, so the sentence is probably out of date. |
| `roles/review-finding-classes.md` | The fixed list of finding classes and fix-at values the reviewer uses (LAB-1474). | 2026-11-24 | OK. This is the signal source for the value measure in the design note. |
| `rules/coordinator-agent-rules.md` | The 13 rules every coordinator-started agent carries. | 2026-11-16 | STALE. Rule 1 limits scope to the `DEMO` space and `nexus-sandbox`; rule 2 reads the kill switch on NEXUS-1891 (the dispatcher now reads LAB-1468; other readers still read NEXUS-1891); rule 4 describes a scratch-branch push; rule 7 says Iris one call at a time, no retries; the opening names the coordinator (NEXUS-1891) as the starter. The oldest file in the repo and every role inherits it. |
| `profiles/managed-agents/agents/pr-reviewer.md` | The Managed Agents definition of the PR reviewer: model, tools, no web access. | 2026-11-24 | OK |

## What the flags say

- Every STALE row traces to two retired facts: the old kill switch (NEXUS-1891; the dispatcher now reads LAB-1468, other readers still read NEXUS-1891) and the scratch-branch dispatch flow (replaced by patch mode). Fixing `rules/coordinator-agent-rules.md` first removes most of the drift in the roles, because each role says it applies those rules in full.
- No file mentions Plane or Kong. The sub-agent handoff flow is not in any file here; the closest is the coordinator-starts-everything model in the rules and the groomer.
- This inventory was produced by one agent in one run. Per the loop in the [design note](design/skill-usage-and-improvement.md), a different agent should check the flags before any file is retired.

