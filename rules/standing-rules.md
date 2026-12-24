---
name: standing-rules
description: How work is done in every repo, by every person, agent and session, whatever the role or the tool.
source: new
---

# Standing rules

These apply to everyone who works on these repos: a person or an agent, in any harness or tool. Lessons live here and in checks, not in an agent's memory, so they survive a change of tool, account or model.

Most of these are goals, because they need judgment. A rule is only a rule when code checks it, so each line names what enforces it, or says "judgment".

| Goal | Why | Enforced by |
| --- | --- | --- |
| Run nothing that hasn't been tested or can't run on our own systems. A third-party script, a downloaded binary or a tool installed from the network at run time needs approval first. | Untested code from outside can do anything, and a run we can't repeat on our own systems can't be trusted. | judgment |
| Write each fact once and link to it. A view built from the source is fine; a second hand-written copy isn't. | Every copy has to be remembered and updated, and the one that's missed misleads the next reader. | judgment |
| Send each kind of work through one lane, built from the services, gateways and tools already in place. Simple means predictable: you know where everything goes and can test it. When the lane jams, fix the lane, not a way around it. | Consistency is what makes work fast, as on an assembly line, and a jam shows what to fix next. | judgment |
| Roll forward: once a pattern works, move everything of that kind to it and remove the old way. The question is which one is next, not whether. Bring anything you find behind up to the current standard in its own PR, or file a ticket for it. | Each old setup left in place is one more to maintain, and people and agents copy it. | judgment |
| Write guidance as goals, with the reason. Call something a rule only when code can check it. | Strict rules for judgment calls cause problems; rules work when they're deterministic. | judgment |
| When a lesson is learned, encode it: a design change, a type, a check or a test first, and text here last. | Nothing fails when an agent skips text; a check catches every repeat. | `skills/encode-corrections/SKILL.md` |
| In repo docs, skills and code comments, write the fact or decision itself, not a ticket reference. Ticket links belong in tickets, PR descriptions and chat. | A reader outside the tracker, or after a ticket is gone, can't follow the reference. | `scripts/tests/test_glossary.py` (glossary); the `no-tracker-ids-in-comments` and `no-tracker-ids-in-docstrings` pre-commit hooks (code comments and Python docstrings, `docs/decisions/tracker-ids-in-comments.md`); the PR reviewer's comment check (`skills/comment-check/SKILL.md`) |
| The reason tickets stay out of the repo, and its one exception (the kill-switch ticket id in the routine prompts), are written down in [no ticket references](../docs/decisions/no-ticket-references.md). | Anyone reusing these files has no access to the tracker, and a rule that needs its reason should point at a file, not a ticket. | `scripts/tests/test_standing_rules.py` |
| An open decision, a reason that can't be found, or a needed review becomes its own ticket: what was found, where, and what decision is needed. | A question in a chat or buried in another ticket's comments gets lost. | judgment |
| People and agents take the same roles. Each role finishes by handing off through the ticket (status, notes, effort) and stops; the next process takes over, and the dispatcher catches what's missed. On an agent PR, the coder fixes review findings, and a watching session doesn't push its own fix. | Whoever does the work, the flow is the same, and two fixes for one finding waste a run; see [review findings need checks](../docs/decisions/review-findings-need-checks.md). | Agent Author PR refuses a patch made against an outdated head |
| One PR is one change, sized for one dispatch. A change too big for that gets split, and a removal gets its own PR. | A large mixed PR is hard to review and costly to re-review. | homelab-infra `scripts/make_agent_patch.py --check` refuses an oversized patch |
| Before removing or replacing something that exists, find out why it was built and whether that reason still holds. | Things that look unused often protect something (Chesterton's fence). | the PR reviewer's Removals check (`roles/pr-reviewer.md`) |
| The skills repo holds finished skills and is their source of truth; your home repo, if you use one, holds unfinished ones; other repos only pull a version and deploy it. | A skill's format defined in a deploy repo drifts from the skill. | judgment |
| Use the terms in [GLOSSARY.md](../GLOSSARY.md), the master glossary. A new or changed term goes there first. | One word per idea, for people and agents alike. | `scripts/tests/test_glossary.py` (the glossary's own layout) |
| In docs, tests and workflows, say "the approved runner" and link the [glossary term](../GLOSSARY.md#approved-runner); never name a runner. | Agents copy whichever runner a repo doc names. | judgment |
| In tickets and docs, state facts directly: no third person about the owner, no outside organizations named in general docs, and no status line repeated in every reply. | It reads clearly and wastes no tokens. | judgment |
| A skill stays portable: a kebab-case folder whose frontmatter `name` matches it, a non-empty description, and no harness path or tool syntax (`.claude/`, `.copilot/`, `.config/opencode`, `mcp__`, `Skill(`). | A skill written against one harness cannot be deployed to the others. | `scripts/tests/test_skill_portable.py` |
