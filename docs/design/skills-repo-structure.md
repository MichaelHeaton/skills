# Design: the structure of the skills repo

Status: **decided.** Mike decided every question in comments on LAB-1325 on 21 Nov 2026 (Mountain), 8:45 AM to 9:17 AM. Q2 was revised at 9:14 AM (pinned packages, no symlinks); the revision supersedes the symlink part of the 8:49 AM Q2 decision. This page records each decision as written in those comments. The proposal it answers is kept after the decisions as an appendix, for the options and reasoning. **Where the appendix and a decision differ, the decision wins.**

Not decided here, and not started: LAB-1326 (migration) is groomed only after LAB-1340 (the skill-writing guide) is merged, informed by LAB-1341 (templates, answer files and artifacts). Nothing in `MichaelHeaton/ai-skills` is edited, moved or deleted until LAB-1326 is groomed and Mike approves it.

## Decisions at a glance

| Item | Decision | Differs from the proposal's recommendation |
| --- | --- | --- |
| Q1 Layout | A, split by type | `roles/` becomes a general `profiles/` layer |
| Q2 Adapters | Per-harness table accepted; desktop installs by pinned package, not symlinks (revised 9:14 AM) | Desktop install mechanism; new Chat Assistant loader |
| Q3 Serving | Tiered, set per profile and enforced by the gateway | Per-profile allowlists, not a global tier |
| Q4 Iris | B, capability map, with C where a format must be exact | Adds C for exact formats |
| Q5 Versioning | Accepted | Direction added: templates, answer files, versioned artifacts (LAB-1341) |
| Q6 Agent docs | A | None |
| X1 Environment-specific content | None in the repo, employer or home | Wider than proposed |
| X2 Account-skill duplicates | The skills repo is the source for everything | Different from proposed |
| X3 Cursor on the Mac | Accept the order, as a phased takeover | Adds the installer's legacy check |
| X4 `claude-skills` | Already archived; nothing to retire | Different premise |
| X5 DEMO-only fence | Kept until the headless runner proves out, then widened by profile | Adds the widening path |

## Decisions, as recorded on LAB-1325

### Q1. Layout (Michael, 21 Nov 2026, 8:45 AM Mountain)

**A, split by type**, with one change.

Principle (his words, summarized): the repo itself stays DRY, with no duplicated content anywhere. Anything a harness needs in a different shape comes from an install or mapping script that generates it; the generated output may repeat things, the source never does.

Change to the proposal: `roles/` becomes a general **`profiles/`** layer (working name). A profile is a named set of rules and skills handed to one consumer, not only an agent role: an agent role (coordinator, coder, groomer...), a human setup (Michael's Cursor, Claude Code on the Mac), a family Chat Assistant user, or a gateway tool profile. Agent-only settings (model, access group, pins, tool profile) sit in the profile, not in the skills. An "agent definition" is just a profile that bundles skills plus runtime settings. The adapters read profiles to build each harness's output. Profiles may keep non-spec frontmatter (yes, as proposed).

Ties to LAB-1339 (per-role gateway tool profiles): the same profile should name both its skills and its gateway tool set, so one file says what a consumer can know and what it can call. Design only; nothing built yet.

### Q2. Harness adapters (Michael, 21 Nov 2026, 8:49 AM Mountain; revised 9:14 AM)

**Accept the per-harness table, with one change: keep symlinks on desktop machines.** *(Superseded at 9:14 AM, see "Q2 revised" below. Kept here as written.)*

- Desktop (Mac, any workstation): workstation-devops clones MichaelHeaton/skills once and symlinks it into each local harness (Claude Code, Cursor, others). One download serves every harness, and a git pull updates all of them at once. Where a harness needs a generated shape (e.g. Cursor `.mdc` rules), the generator writes into a build folder inside the checkout and the symlink points there, so the source stays DRY.
- Michael's reason: Cursor went stale because the skills weren't updated or redeployed for about two months while he worked in the web interface, not because symlinks drift. The fix is freshness, not a different mechanism.
- Freshness: workstation-devops adds a scheduled weekly job (launchd on the Mac) that pulls `main` and re-runs the generator, and a visible staleness warning if the checkout falls behind. He also wants the workstation playbook itself run more often for patching, given how fast CVEs are being found now.
- Cloud and unattended loaders unchanged from the table: Claude Code cloud via the plugin or fetch-at-SHA, headless `claude -p` fetch at a pinned SHA, claude.ai zips only for skills without an Anthropic-made twin (default accepted).
- New loader to add: **Chat Assistant (LibreChat at chat.specterrealm.com)** must get the skills too. Expected route: served through agentgateway (Q3 / NEXUS-1936 `load_skill`), since LibreChat reads tools rather than skill folders. To confirm in Q3.

#### Q2 revised (Michael, 21 Nov 2026, 9:14 AM Mountain, with X3)

**No symlinks after all.** Because skills are templates rendered from a local answer file (X1, LAB-1341), a symlink into the repo would point at unrendered templates. Instead, workstation-devops (Ansible) installs a **pinned version of the skills package**: it fetches the pinned artifact, renders it with the machine's answer file, runs the checks (lint, tool names) so a broken build never lands, and installs the output into each harness folder (Claude Code, Cursor, others). Updating means moving the pin and rerunning the playbook; the weekly scheduled run stays, now as "rerun the playbook at the current pin" rather than a git pull. Supersedes the symlink part of the 8:49 AM Q2 comment.

### Q3. Connector serving (Michael, 21 Nov 2026, 8:54 AM Mountain)

**Tiered (both always-listed and on-demand), but set per profile, not open to any agent at will.**

- Each profile (Q1) names two lists: skills always listed for that consumer, and skills it may load on demand. An agent cannot load a skill outside its profile; some agents are deliberately locked to a narrow set to guide what they do. The gateway enforces the profile's allowlist, the same way LAB-1339 scopes tools per profile.
- Agents may see a catalogue of other skills (names and one-line descriptions only), so they can say what would have helped.
- **Friction from the agent's point of view:** every agent can file tickets and must file one when something blocks it, slows it, frustrates it or tires it out, or when a skill or tool it can see (but not use) would have made the job easier or faster. These go to PRJ-67 (friction, one ticket per cause, per the standing rule). Michael reviews each request against the agent's intended scope before granting it. Granting means changing the profile, through a reviewed PR.
- Generated index with the `serve:` flag (always-listed / on-demand / local-only): kept as proposed; the per-profile lists are what actually decide exposure.
- Open research (not decided): goal-oriented skills (state the outcome and constraints, let the model plan) may work better with current models than the step-by-step instructions most of the old skills use. Filed as a research task in PRJ-74; LAB-1326's rewrite should wait on it.

### Q4. Iris references (Michael, 21 Nov 2026, 8:57 AM Mountain)

**B, a capability map, with C (a script per action) only where a format must be exact** (e.g. the claim comment).

- Skills name the action, not the tool. `references/iris-capabilities.md` maps each action to its tool name per surface (full Iris MCP, /mcp/daily, future Go) and notes gaps (e.g. criteria ticking: full only until LAB-1323).
- CI fails if a skill or profile names a tool that exists on no surface, checked against a stored snapshot of each surface's tools/list; refreshing the snapshot is a small step after each tool change.
- Routine selections are referred to by saved-search name (`references/iris-saved-searches.md`); the searches live in Iris. Rule: propose a saved search when the same ad hoc query is written twice (NEXUS-1929).
- Go-rewrite column: left empty until those names exist.

### Q5. Versioning, rollout, tests, review (Michael, 21 Nov 2026, 9:01 AM Mountain)

**Accept** (commit SHA as version, tags for named releases; interactive follows main, unattended pinned; lint tier 1 with the migration, trigger and behaviour tests as later tickets; every change a PR, PR-reviewer agent checks, Michael merges), **with one direction added (backlog, not decided in detail):**

- Skills become **templates** (Jinja-style placeholders such as the ticketing system, git host, gateway, cloud) rendered at build time from **one answer file per environment** (e.g. home: Iris, GitHub, agentgateway; work: Jira for UV and Adobe). A change of system is one edit to the answer file, not "change GitHub in 47 places". The Q4 capability map becomes part of that answer file.
- Builds produce **versioned artifacts** (one package per environment and harness, named by version and commit). Consumers, especially unattended ones, pull an artifact at a pinned version instead of reading the repo at a SHA. Where artifacts live (GitHub Releases, as nexus does in NEXUS-1825, or a package registry) is open.
- Desktop symlinks (Q2) still apply: the weekly job renders the home build locally and the symlinks point at it. *(Superseded by the Q2 revision at 9:14 AM: the installer renders the pinned package into each harness folder.)*

Filed as LAB-1341 (backlog, research and design).

### Q6. Where repo agent docs end (Michael, 21 Nov 2026, 9:04 AM Mountain)

**A.** Each repo has one canonical AGENTS.md (facts true of that repo only: build and test commands, layout, local conventions, reviewers); CLAUDE.md is a short import of it plus Claude-only notes. Procedures used by two or more repos live in the skills repo; AGENTS.md links to skills by name and never copies their steps. The skills repo's own AGENTS.md carries no skill counts.

### X1. Environment-specific content (Michael, 21 Nov 2026, 9:07 AM Mountain)

**No environment-specific content in the skills repo at all, employer or home** (wider than proposed).

- The repo holds only generic templates plus an example answer file (`answers.example.yaml` or similar). Anyone who clones it can fill in their own answers.
- The real answer file lives on the user's own system, outside the repo. The first deploy creates it from the example and asks for values; later deploys check for new keys and ask only for those.
- Each environment's packages are built locally from its own answer file: home (Iris, GitHub, agentgateway, specterrealm), UV and Adobe (Jira and their systems). Nothing environment-specific is ever committed or shipped from the repo.
- Secrets: the answer file holds what each environment needs; recommendation (not decided) is that it holds references (Vault paths, 1Password items) rather than secret values where possible.
- The ~9 employer-domain skills in ai-skills: their generic parts become templates; anything that can't be generic stays outside the repo with that environment's answer file. The lint blocks employer and home-specific terms (specterrealm, Iris hostnames, Adobe, UV names) from the source. This also covers LAB-1341.

### X2. Account-skill duplicates (Michael, 21 Nov 2026, 9:10 AM Mountain)

**The skills repo is the source for everything**, including the seven skills that are also claude.ai account skills (brain-dump, comms-write, decision-council, dev-team, grill-me, humanizer, lean-context). claude.ai gets the generated package from the build (Q2); nothing is edited in claude.ai directly.

Added rule for repo-level skills: a repo may have its own skills (in that repo, not the skills repo) when they are genuinely about that repo, e.g. where its docs live, its support channels, its own tools. A repo-level skill is never a 1:1 copy of a shared skill. If it starts from one, it gets a distinct name and is rewritten around that repo's needs. Generic procedures stay in the skills repo and are referenced by name (Q6).

### X3. Cursor on the Mac (Michael, 21 Nov 2026, 9:14 AM Mountain)

**Accept the order, done as a phased takeover.** The installer first inventories what is already on the machine (symlinked or copied skills, Cursor rules, ai-skills leftovers) and reports every collision with a package skill. For each one it asks: take over with the package version, or keep the current one for now. It records what the package owns (a manifest) so reruns know which files are its own. The report shows how many legacy skills remain; ai-skills is archived only when that count reaches zero and Cursor and Claude Code are proven to load from the package.

Michael's note on speed: a fast cutover (copy everything over and ship the installer) is possible today, but he doesn't want it: the old skills, especially the ticketing ones, are full of GitHub-specific terms and would carry the same problems over. He prefers to do it right and drop skills along the way.

### X4. The `claude-skills` repo (Michael, 21 Nov 2026, 9:16 AM Mountain)

`claude-skills` has already been archived for months. Nothing new to retire; the ai-skills scripts that still reference it are stale and go with ai-skills. The installer's legacy check (X3) also reports anything on a machine still pointing at claude-skills.

### X5. The DEMO-only fence (Michael, 21 Nov 2026, 9:17 AM Mountain)

Keep the coordinator's DEMO-only / nexus-sandbox fence until the headless runner (LAB-1327) passes its proof run on DEMO. Then widen one step at a time, by profile (Q1/Q3), starting with the skills repo and agent-ready LAB tickets; agents' friction tickets (Q3) inform what to grant next. Each widening is a reviewed change to the profile and the rules file.

## What follows from the decisions

These are pointers, not new decisions.

- LAB-1340 (skill-writing guide) lands first; LAB-1326 is groomed after it, informed by LAB-1341 (templates, answer files, artifacts).
- Where a decision touches another ticket: LAB-1339 (per-role gateway tool profiles), LAB-1323 (criteria ticking on the daily surface), NEXUS-1936 (serving skills from the Nexus MCP), NEXUS-1929 (saved searches), LAB-1327 (headless runner proof run).
- The workstation-devops changes in Q2 and X3 (pinned package install, weekly rerun, legacy check) live in that repo, not here.

---

# Appendix: the proposal as it was put to Mike

Everything below is the proposal text of 20 Nov 2026, unchanged except for its status line. It is kept for the options and reasoning. Its wording "nothing is decided" described that moment, not this page.

Proposal status at the time: **nothing was decided.** Written for LAB-1325 on 20 Nov 2026 (evening, Mountain). Every recommendation below is a suggestion for Mike to accept, change or reject. No ticket should be filed or migration step taken from this page until he says so. LAB-1326 (migration) is not started.

Inputs: the LAB-1324 inventory (`docs/inventory/skills-inventory.md`, draft PR #6), `docs/design/scheduled-coordinator.md`, and the tickets LAB-1288, NEXUS-1936, NEXUS-1929, LAB-1318 and LAB-1321. I have not read the 120 old skill bodies line by line (the inventory says the same); this page leans on the inventory's classification.

## How to answer

Each question has options, a recommendation and a one-line "what I need from you". Reply on LAB-1325 with, for example, `Q1 A, Q2 B, Q3 recommend, ...`. "Recommend" means take my recommendation. Anything you leave open stays open; the migration ticket is groomed only from questions you have answered.

## What the inventory says that shapes the design

| Finding (inventory) | Why it matters here |
| --- | --- |
| 120 skills, 10 agents, 28 hooks, 3 Cursor rules in ai-skills; 4 roles and 1 rule in skills | Two formats and two frontmatter schemes already exist (`version`/`principles_version` vs `access_group`/`pins`/`model`). Neither is the plain Agent Skills `name` + `description`. |
| `CLAUDE.md:25` says copy-only; `install-system.sh` and `deployment.md` say symlink-only | What Cursor and Claude Code read on the Mac depends on which install ran last. The new design must make this impossible, not just document it. |
| Cursor rule `02-ticket-workflow-status.mdc` still describes the old board and Jira | A stale always-on rule outranks every skill. Rules need an owner and a lint. |
| About 9 employer-domain skills in a public repo | Where these live is a prerequisite for choosing a layout (see "Cross-cutting items", X1). |
| 7 skills duplicate claude.ai account skills; `desktop-upload-state.json` records no upload ever | The claude.ai route is manual and unmeasured today. |
| Nothing in either repo mentions Iris, agentgateway, Executor or NEXUS-1936 as a way to load skills | Connector serving is greenfield. |
| The only "served" path today is the scheduled coordinator reading roles and rules at a pinned SHA | That pattern works and is the one to generalize. |

## Q1. Layout: skills, rules, roles and shared references

Goal from the ticket: one rule lives in one file, and every role and harness reuses it.

**Option A, split by type (recommended).** One directory per kind of thing, composition by reference:

```
skills/<name>/SKILL.md        procedures; Agent Skills frontmatter only (name, description)
skills/<name>/scripts/        deterministic steps the skill calls
skills/<name>/references/     material only that skill needs
rules/<name>.md               standing preferences, one rule set per file
roles/<name>.md               a role = which rules + which skills + model + access group
references/<name>.md          facts shared by several skills (Iris tool map, stale-facts list, glossary)
adapters/                     build script and per-harness templates (Q2)
evals/                        trigger and behavior tests (Q5)
docs/                         design, inventory, runbooks
```

A role file lists `rules:` and `skills:` by name. It never copies their text. Today's `coder`, `groomer`, `pr-fixer`, `pr-reviewer` and `coordinator-agent-rules` move over as they are, with `roles/*` keeping their current frontmatter (they are not Agent Skills, so the spec does not bind them).

**Option B, split by domain** (`homelab/`, `iris/`, `git/`, `docs/`), with rules and skills side by side. Easier to browse, but a role then spans four directories and a rule has no single home. Worse for the "one rule, one file" goal.

**Option C, role-first** (`roles/coder/{rules,skills}`). Reads well for one role, but any skill used by two roles is either duplicated or symlinked, which is the drift this design exists to prevent.

Why A: the Agent Skills layout (one directory per skill, `SKILL.md` inside) is what Claude Code, claude.ai uploads and `skill://` serving all expect, so the skills directory can be used unchanged by every consumer in Q2 and Q3. Roles and rules are Mike's own types and stay outside it.

Smaller points inside this question, each with my default:

- Consolidation target from the inventory: 120 skills become roughly 35 keep, 31 fix, and the 36 "merge" skills collapse into about 8 families (git recovery, sandbox handoff, agent-output verify, review, Iris ticket flow and so on). The merge families are a LAB-1326 decision, not made here.
- Hooks: keep a small `hooks/` for the guards that survive (secret scan, `.env` block, branch guard rewritten for the App flow). The nudge-reminder hooks go with the skills they point at. Hooks are Claude Code only, so they live under `adapters/claude-code/`, not in the shared layers.
- Memory files and the old `AGENTS.md`/`CLAUDE.md` of ai-skills are not carried over (inventory: retire).

**What I need from you:** A, B or C. Also whether roles may keep their non-spec frontmatter (my default: yes).

## Q2. Harness adapters: one repo, four loaders, no drifting copies

Loaders to serve: Cursor, Claude Code (laptop and cloud), claude.ai account skills, headless `claude -p` (LAB-1288).

Mechanisms:

1. **Symlinks** from each harness's directory into a checkout.
2. **Generated output**, built from the repo by one script and either committed or built in CI.
3. **Plugin packaging** (a Claude Code plugin and marketplace entry in the repo).
4. **Fetch at a pinned SHA** at run time (what the coordinator does today).

| Harness | What it needs | Recommended mechanism | Open point |
| --- | --- | --- | --- |
| Claude Code, laptop | skills, agents, hooks, global `CLAUDE.md` | Plugin packaging (3) generated from `skills/`, `roles/` and `adapters/claude-code/`, installed by git ref. No symlink farm. | Plugin install from a git source and pinning by ref: believed supported, not tested here. |
| Claude Code, cloud and web | same, but containers never run `make install-system` | Same plugin, enabled in the repo's `.claude/settings.json`, or fetch at a SHA (4) in the session start hook. | Whether cloud sessions load a project-declared plugin: to verify before relying on it. |
| Cursor | always-on rules, pointer to `AGENTS.md` | Generated `.mdc` rules (2), one per rule in `rules/`, plus one pointer rule. Skills are reached by name through `AGENTS.md`, not copied. | Whether `~/.cursor/rules/*.mdc` is read at all as a user-level location, and whether this Cursor version reads Agent Skills directly. Both to check on the Mac (inventory lists the same item). |
| claude.ai account skills | one zip per skill, uploaded by hand | Generated zip per skill (2) as a release artifact tagged with the SHA. Upload only skills that have no Anthropic-provided twin. | Nothing records an upload today; decide whether claude.ai is worth keeping as a loader (Q3 gives an alternative). |
| Headless `claude -p` | skills and rules at a pinned SHA, empty config dir, never a plan login | Fetch at SHA (4) into a per-run working copy; `scripts/run-headless-role.sh` from PR #5 already takes this shape. | LAB-1288's own open questions (host vs Kubernetes Job, gateway route) stay there. |

How drift is prevented, in order of strength:

- **One source.** Only `skills/`, `rules/`, `roles/`, `references/` are edited by hand. Everything per-harness is generated.
- **CI rebuilds every adapter on each PR** and fails if the generator errors or a generated file is checked in out of date. Generated output is not committed; it is published as a build artifact named by the commit SHA.
- **A drift check on the consumer side**: the Mac install and the headless wrapper print the SHA they loaded. A mismatch with the pinned SHA is a visible error, not a silent copy.

Symlinks as the main mechanism (option 1): not recommended. They cannot reach cloud containers or claude.ai, and the copy-versus-symlink contradiction in ai-skills is the evidence that they drift in practice. They remain fine for a local developer checkout of this repo.

**What I need from you:** accept the per-harness table, or choose one mechanism for all. Also: keep claude.ai as a loader (default: only for skills without an Anthropic twin) or drop it.

## Q3. Connector serving: agentgateway, Executor or the Nexus MCP

What has to be true of the repo for it to be served as `skill://` resources or through a `load_skill` tool (NEXUS-1936, SEP-2640 draft):

1. **Each skill directory is self-contained.** No paths outside its own directory, no `~/.claude` or macOS paths, no reliance on local scripts the server cannot run. The inventory has a "connector candidate" column for exactly this (yes, maybe or no per skill); I have not counted it, so the share of skills that qualify today is unknown.
2. **Strict frontmatter.** `name` and `description` only, so any client can list it. The description does the triggering work; it has a length cap (my default: 300 characters), enforced by lint.
3. **A generated index** (`skills-index.json`): name, description, path, commit SHA, size in tokens, and a `serve:` flag (`always-listed`, `on-demand`, `local-only`). The index is the only thing a connector needs to list skills.
4. **Scripts are labelled.** A skill whose steps need a local script says `local-only` and is not served; its prose can still be served as guidance.
5. **Push, not pull.** Nexus never reads repos directly (NEXUS-1936), so the repo's CI publishes the index and the skill directories at the SHA, and the connector serves that snapshot. Which skills a space or group can see is NIAM's job and is not designed here.
6. **Nothing secret and nothing employer-specific** in anything served. A lint blocks it (Q5).

Options for how the model finds a skill:

- **Always-listed descriptions.** The connector's tool or resource list carries every description. Costs tokens on every session whether or not a skill is used; benefit is automatic triggering, like account skills.
- **On-demand only.** A `load_skill(name)` tool plus a search. Costs nothing until used, but a skill that is never fetched never fires, and each fetch costs the whole body.
- **Tiered (recommended).** About 10 to 15 skills flagged `always-listed` (the ones that must fire on their own, such as the Iris ticket flow and git hygiene). The rest are `on-demand`, found through `load_skill` and a short generated catalogue. Roles list their skills explicitly, so a role run loads exactly what it needs regardless of tier.

Rough token arithmetic, as an estimate to be measured in LAB-1326: the old skill bodies total about 950 KB, which is roughly 240,000 tokens if all were loaded, so loading everything is not an option. The 120 descriptions at about 60 tokens each are around 7,000 tokens, which is why even "always-list everything" is affordable but still wasteful; listing about 15 costs under 1,000. After the merges in Q1, both figures fall.

Unknowns that decide the build-versus-buy in NEXUS-1936 and cannot be settled here: which Claude clients read `skill://` natively (research ticket NEXUS-1937), and whether agentgateway or Executor will serve resources of this kind at all. The LAB-1324 inventory found no mention of either in the repos, and the NEXUS-1936 ticket says their docs do not mention skills.

**What I need from you:** tiered, always-listed or on-demand only. Whether the index and `serve:` flag belong in this repo regardless of how NEXUS-1936 ends up (my default: yes, they are cheap and every option needs them).

## Q4. Iris: skills that survive the tool trim and the Go rewrite

Evidence from this session: the same capability has different tool names on different surfaces. The full Iris connector exposes `iris_ticket`, `iris_ticket_update`, `iris_ticket_comment` and so on, while the daily surface exposes `get_ticket`, `update_ticket`, `triage_tickets` (LAB-1318). The daily set is also missing create, link, labels, log effort and criteria ticking (LAB-1323), so a skill written against one surface fails on the other, and a skill written against today's names fails after LAB-1321 and the Go rewrite.

**Option A, tool names inline** (as today). Fastest to write, breaks on every rename.

**Option B, a capability map (recommended).** Skills say what to do ("claim the ticket", "tick a criterion with its evidence", "log effort", "run the agent-ready search") and link to `references/iris-capabilities.md`. That one file maps each capability to its tool name on each surface (full, daily, future Go) and notes gaps (for example "criteria: full only, until LAB-1323"). A tool rename or trim then changes one file.

**Option C, a thin wrapper script per capability.** Deterministic and testable (matching the preference for scripts over prompts), but needs a runtime for the scripts in every harness, and an agent calling MCP tools directly cannot use it.

Recommendation: B now, with C only for steps that must be exact (for example the claim-comment format). A CI check compares every tool name mentioned in skills and roles against a checked-in snapshot of each surface's `tools/list`, and fails on a name that exists in none. Refreshing the snapshot is a small manual step after each tool change.

Saved searches (NEXUS-1929): routine selections (agent-ready, waits on Mike, groomer cleanups) are referred to by saved-search name, listed in `references/iris-saved-searches.md` with what each answers and who owns it. A rule in the shared rules says: propose a new saved search when the same ad hoc query is written twice. The searches themselves live in Iris, not in this repo; the repo only holds the names. NEXUS-1929 has no groomed criteria for the repo side yet beyond its three, which this satisfies if accepted.

**What I need from you:** A, B or C. Whether the capability map should name the Go-rewrite tools now (unknown to me) or leave a column to fill.

## Q5. Versioning, rollout, tests and review

**Versioning.**

- Option A, per-skill `version:` in frontmatter (ai-skills today). Needs hand bumping and conflicts with the spec's minimal frontmatter.
- Option B, the commit SHA is the version (recommended). Already how the coordinator pins; tags (`v2026.11.1`) mark releases people name in conversation.

**Rollout.**

- Interactive use (Mac, Cursor): follows `main`; the session prints the SHA it loaded.
- Unattended runs (scheduled coordinator, headless `claude -p`): pinned SHA per run, as `scheduled-coordinator.md` and LAB-1288 do. Promotion is a pull request that changes the pin, so a skill change reaches unattended agents only after review.
- The `pins: []` field already in the role frontmatter keeps its meaning: per-role pins for exceptions. I suggest defining it in `docs/` when roles move; today it is undocumented.

**Tests, in three tiers (cheap first):**

1. Static lint on every PR: Agent Skills frontmatter valid, description length, no secrets (the old gitleaks config is worth carrying), no listed stale facts (Kong, the old AWS account, Plane, the SpecterRealm and McCleaton GitHub orgs, "realm", old MCP server names), no employer-domain terms, every referenced tool name present in a snapshot (Q4), every relative link resolves.
2. Trigger tests for skills flagged `always-listed`: a list of prompts that should and should not load the skill, run against a model on request, not on every PR.
3. Behavior evals for roles that change state (`coder`, `groomer`, `pr-fixer`): fixtures such as the DEMO tickets, run before moving a pin for unattended agents.

**Review.** Every change is a PR with `CODEOWNERS` as today. The `pr-reviewer` role reviews skill PRs against the lint output. Mike merges; agents never do. A skill edit that changes an unattended role's behavior says so in the PR body.

**What I need from you:** SHA as version, and the interactive/unattended rollout split. Which test tiers to build first (my default: tier 1 only for LAB-1326, tiers 2 and 3 as separate later tickets).

## Q6. Where repo agent docs end and the skills repo begins

Rule proposed: a fact belongs in a repo's own `AGENTS.md` if it is true of that repo only (build and test commands, layout, local conventions, who reviews). A procedure belongs in the skills repo if it applies to two or more repos. A skill never contains a repo-specific path, and a repo's `AGENTS.md` links to skills by name and never copies their steps.

- **Option A, `AGENTS.md` canonical, `CLAUDE.md` a short import of it (recommended).** One file per repo for every harness. Cursor and several other tools read `AGENTS.md`; Claude Code reads `CLAUDE.md`, which is two lines pointing at it. Claude-only items (permission notes) go in `CLAUDE.md` below the import.
- **Option B, two full files per repo.** Drifts, as the stale `AGENTS.md` (64 versus 120 skills) shows.
- **Option C, no per-repo docs; everything in skills.** Fails for repo-specific build facts and bloats every session.

For the skills repo itself: a short `AGENTS.md` (layout, the lint, how to propose a change) and the `CLAUDE.md` import; no skill-listing counts, since those go stale (the inventory's 64 versus 120).

**What I need from you:** A, B or C.

## Cross-cutting items the design depends on

These were not in the ticket's six questions, but a choice above is hard to make without them. Same rule: recommendations only.

- **X1. Is the skills repo public, and where do employer-domain skills go?** The inventory finds about 9 employer-domain skills and says the old repo is public. If the skills repo is or may become public, employer-domain skills must not enter it. Recommend: they go to the private work repo already named in `local.json` (`repos.work_skills`), outside this design; the lint in Q5 blocks them from this repo. Needs your confirmation per skill in LAB-1326 anyway.
- **X2. Duplicates of claude.ai account skills** (brain-dump, comms-write, decision-council, dev-team, grill-me, humanizer, lean-context, plus the harness built-in `update-config`). Recommend: keep a copy in the repo only where the repo version is different on purpose; otherwise rely on the account copy and do not store it twice. Decide per skill in LAB-1326.
- **X3. Where the Cursor-on-Mac case lands.** The Mac still loads ai-skills Cursor rules (`00-read-agents.mdc` and others). Archiving ai-skills without repointing them leaves Cursor following a stale `AGENTS.md`. Recommend: the Q2 Cursor adapter ships and is installed on the Mac before ai-skills is archived. Items marked "to check on Mac" in the inventory are the checklist.
- **X4. Third repo.** `claude-skills` (legacy mirror) is referenced by ai-skills scripts and is in the retirement picture, but is not in this project's repo list. Recommend: confirm it is retired with ai-skills; no design content depends on it.
- **X5. Conflicts between ticket and repo.** `coordinator-agent-rules.md` limits agents to the DEMO space and `nexus-sandbox`, so the repo's own roles cannot yet work LAB tickets such as this one. That scope is Mike's to widen and is not changed here.

## What this proposal does not do

- It does not choose merge families, retire or keep any skill, or move a file. That is LAB-1326, groomed only after the answers above.
- It does not touch `MichaelHeaton/ai-skills`.
- It makes no claim about client support for `skill://`, Cursor skill loading, or plugin install from a git ref beyond what is marked "to verify". Those are the first things LAB-1326 or a spike should check.
- It does not design NIAM visibility, the Go rewrite's tool names, or the headless runner (LAB-1288).

## Summary of recommendations

| Q | Recommendation |
| --- | --- |
| 1 Layout | A: split by type; roles list rules and skills by name |
| 2 Adapters | Source of truth plus generated per-harness output; plugin for Claude Code, generated rules for Cursor, zips for claude.ai, fetch-at-SHA for headless; CI rebuild; no symlink farm |
| 3 Serving | Tiered: about 15 always-listed, the rest via `load_skill`; generated index with `skills-index.json` `serve:` flag |
| 4 Iris | B: capability map plus tool-name snapshot check; saved searches referenced by name |
| 5 Versioning | SHA as version; follow `main` interactively, pinned SHA unattended; lint first, evals later |
| 6 Agent docs | A: `AGENTS.md` canonical, `CLAUDE.md` imports it |
