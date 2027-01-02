# Skill writing guide: goal-oriented or step-by-step

Status: proposal for review. Nothing here is decided until Mike says so.
Written 21 Nov 2026 (Mountain) for the planned rewrite. Part of the decided design in
[skills-repo-structure.md](skills-repo-structure.md); this guide adds only the writing style.

## Summary

- **Recommendation: write goal-first, and make each step as strict as its risk, not the whole skill.** A skill states
  the outcome, the constraints, and how to tell it is done, and lets the model plan the route. Where a step must be
  exact, or where a mistake is costly or irreversible, that step is written as an exact instruction, and where it is
  repeatable it is a script the skill runs.
- This is a hybrid, not a switch. Anthropic's own authoring guide frames the choice per step ("degrees of freedom":
  high, medium, low), not per skill, so "goal-oriented vs step-by-step" is the wrong unit.
- **What the tests showed.** Tested on Opus 5.6 and Sonnet 5.6, a short version did as well as or better than the
  longer text for every skill listed in [Testing the choice](#testing-the-choice). One of them did no better than
  no skill at all.

## What the sources say

Fetched 21 Nov 2026. Quotes are short and exact; everything else is paraphrase.

1. **Match specificity to fragility.** Anthropic's skill authoring guide says to "match the level of specificity to
   the task's fragility and variability". High freedom (plain-text direction) fits tasks where "multiple approaches
   are valid" and "decisions depend on context". Medium freedom (a template or parameterized script) fits a
   preferred pattern with some variation. Low freedom (a specific script, few or no parameters) fits operations
   that are "fragile and error-prone" or where "a specific sequence must be followed". Its image: a narrow bridge
   with cliffs needs exact guardrails; an open field needs a direction. [1]
2. **Claude is already capable; spend tokens only on what it lacks.** "Default assumption: Claude is already very
   smart." Each paragraph should justify its token cost. Keep `SKILL.md` under 500 lines and push detail into files
   loaded on demand, one level deep. [1]
3. **Prefer general instructions over prescriptive steps for reasoning.** The prompting guide says a prompt such as
   "think thoroughly" "often produces better reasoning than a hand-written step-by-step plan", because the model's
   reasoning "frequently exceeds what a human would prescribe". It also says to give sequential numbered steps
   "when the order or completeness of steps matters". Both statements are in the same document; they do not
   conflict, they split by whether order matters. [3]
4. **Explain why.** "Providing context or motivation behind your instructions ... can give Claude more information
   about your goals", and the model "can generalize from the explanation". The public `skill-creator` skill says
   the same: explain the why rather than "heavy-handed" capitalized MUSTs, and keep the skill general instead of
   fitted to a few examples. [3][5]
5. **Shouting backfires on current models.** The prompting guide says newer models are more responsive to the system
   prompt, and instructions written to fix undertriggering can now overtrigger; the fix is to soften "CRITICAL: You
   MUST use this tool when..." to "Use this tool when...". [3]
6. **Scripts for deterministic work.** The Agent Skills engineering post says some operations are better suited to
   code: sorting by token generation is "far more expensive" than running a sort, and "many applications require
   the deterministic reliability that only code can provide". The authoring guide adds that pre-made scripts are
   more reliable than generated code, save tokens, and keep results consistent; say whether the model should run
   the script or read it. [1][4]
7. **Validation loops and checklists for multi-step work.** The guide's pattern is run a validator, fix, repeat, and
   a copyable checklist for complex workflows; its stated reason is that "clear steps prevent Claude from skipping critical validation". [1]
8. **Test per model, and build evals first.** Effectiveness depends on the model; what works for the most capable
   model may need more detail for a smaller one. Write evaluations before extensive documentation, measure a
   baseline without the skill, and write only enough to close the gap. [1][4]
9. **Tools by full name.** Skills that call MCP tools should use fully qualified names (`Server:tool`) to avoid "tool
   not found". [1] This is the one point where Anthropic's advice pulls against our Q4 decision; see
   [Surviving tool renames](#surviving-tool-renames).

Public skill repos I looked at: the Anthropic `skills` repository's `skill-creator` [5] (goal and why oriented,
scripts for repeated helper work, evals with a held-out description test). I did not survey other community repos
in depth, so I make no claim about their conventions.

## Comparing the two styles on what matters here

| Question | Goal-oriented (outcome, constraints, done-criteria) | Step-by-step (numbered procedure) |
| --- | --- | --- |
| Unattended runs (scheduled coordinator) | Strong when the environment varies, since the model adapts. Weak where nobody is watching and a wrong adaptation is costly, unless the stop conditions and done-criteria are explicit. | Strong for a fixed, short sequence. Brittle when a step no longer applies: the model either follows it blindly or silently skips it. |
| Token size | Short. Cost is mostly the description and a few constraints. | Longer. Long procedures also tempt the model to restate each step, and they grow as edge cases are patched in. |
| Surviving tool renames (Q4) | Good: it names the action ("claim the ticket"), which the capability map resolves per surface. | Poor if steps name tools inline; fine if each step names an action and the map resolves it. |
| Auditability and review | Needs good done-criteria, or a reviewer cannot tell a right route from a wrong one. | Easy to diff and review; the plan is written down. |
| Failure mode | Does something reasonable but not what you wanted (scope drift, over-eagerness, skipped check). | Does exactly what is written, including when it is wrong for this case. |
| Newer models | Match their strengths; Anthropic's guidance favours general direction for reasoning. | Over-specified steps can fight the model's own planning, and tuning written for older models can over-trigger. |

The two styles fail differently, so the choice is about which failure you can afford, step by step.

## The rule: choose the style per step by what an error costs

Ask these in order for each step of a skill. The first "yes" decides.

1. **Is it exact, repeatable and checkable by code?** (a format, a command with fixed flags, a naming rule, a
   calculation, a file transform.) Make it a **script**. The skill says when to run it and what its output means.
2. **Is it irreversible, outward-facing, a security step, or a shared-state change** (merge, delete, post, push,
   permission, secret handling)? Write it as an **exact instruction** with the stop condition and who approves.
   Keep the model out of the decision to skip it. Prefer a script that refuses unsafe input.
3. **Must a set of things happen in order, or must none be skipped** (a pre-flight, a hand-off)? A **short numbered
   checklist** the model copies and ticks. Say why each item exists.
4. **Everything else:** state the **goal and constraints** and let the model plan.

If you cannot name the failure a strict step prevents, it is probably padding. Delete it or turn it into a
constraint.

### When step-by-step or a script is still required

Required, not optional:

- **Exact formats.** A claim comment, a PR body header, a commit trailer, a frontmatter block, a file name pattern,
  a JSON shape another program parses. Give the exact format, or better a script or template that emits it.
- **Security and safety steps.** Secret handling, scope fences, kill-switch checks, "never push as the owner",
  approval gates. State them as unconditional rules with the reason, in an "Always" or "Never" list. Do not leave
  them to the model's judgement, and do not bury them in prose.
- **Irreversible or shared actions.** Merge, delete, force-push, release, apply, send. The step names the
  confirmation it needs.
- **Ordered operations with real dependencies.** A migration, an install, a deploy sequence where step 3 breaks if
  step 2 did not run.
- **Anything a verifier can check.** If a command can say pass or fail, run it, do not describe it.
- **Weaker target models.** If a skill must also run on a smaller model (Anthropic suggests testing across the
  models you use), the goal-first body may need more guidance or one worked example. Test it there before relying on
  it.

### The rule for moving exact steps into scripts

Move a step into a script when **any** of these hold:

- It runs more than once with the same shape (the same step appears in two or more skills, or in every run).
- Its output must be byte-exact or machine-read.
- You catch yourself writing "exactly", "always in this order", or a list of flags the model must not change.
- It is a check with a pass or fail answer (lint, tool-name check, link check).
- Two runs by two models produce different results for it.

Then:

- The skill states the **goal, when to run the script, the input, and how to read the result**. It does not copy
  the script's logic into prose (one source, per the DRY principle).
- The script handles its own errors and prints a clear message; it does not "just fail and let the model figure it
  out" [1].
- Say whether the model should **run** it (default) or **read** it as reference.
- Constants are explained, not magic numbers [1].
- A script needs a runtime on every harness that loads the skill. A skill whose script cannot run on a surface is
  marked `local-only` in the index (Q3), and its prose is still usable as guidance.
- Scripts live in the skill's own `scripts/` folder, never outside it (design rule: each skill directory is
  self-contained).

If a step is exact but runs once, in one skill, with no script runtime available, write it as an exact numbered
instruction and open a ticket to script it the second time it is needed. This matches the standing preference for
deterministic scripts and runbooks over prompts for repeatable steps.

## Templates

Both templates keep the frontmatter to the Agent Skills fields `name` and `description` only (Q1, Q3). Role or
profile files may carry their own extra frontmatter; model-invoked skills do not.

**Exception — gateway-served skills.** A skill served through the gateway's skill tools adds `roles` and `version`
([decision](../decisions/gateway-skill-front-matter.md)).

**Exception — skills tested with a second file.** A skill whose scenarios need another file's text lists it in `reads`, so
`scripts/skill_fixtures.py` puts it in the prompt.

**Exception — user-invoked orchestrators.** Skills that only run when a person types `/name` (not when the model
autoloads) may add `disable-model-invocation: true`, following the Pocock composable pattern
(`grill-me`). That key is invocation wiring, not provenance; do not put adaptation metadata in frontmatter.
Coordinator agents call the **model** skills (`grilling`, `domain-modeling`, …) directly; they never load a
user wrapper.

**Exception — fixture runs.** A skill whose eval scenarios need the text of another file may list it in
`reads: [path]`. A fixture run has no tool to open the file, so `scripts/skill_fixtures.py` puts its text in the
prompt, and a change to that file selects the skill's scenarios. It changes nothing when the skill runs for real.

### Template A: goal-oriented skill (default)

````markdown
---
name: <verb-noun, lowercase and hyphens, no "claude" or "anthropic">
description: <Third person: what it does, then "Use when ..." with the triggers. Under 300 characters.>
---

# <Title>

## Goal
<One or two sentences: the outcome, and who or what it is for.>

## Why this matters
<The reason, in a few lines, so the model can judge cases the skill did not list.>

## Constraints
- <Hard limits: scope, what must not change, what needs approval.>
- <Each with its reason, where the reason is not obvious.>

## Always / Never
- Always <security, format or safety rule>. <Reason.>
- Never <irreversible or out-of-scope action>. <Reason.>

## Done when
- <Observable, checkable criterion, and how to check it.>
- <A second criterion. Name the command, saved search or file that proves it.>

## If you cannot finish
<Where to stop and what to leave behind: the comment, the wait, the state left clean.>

## References
- <capability or reference file, one level deep>: when to read it.
- `scripts/<name>`: what it does, run it when <condition>.
````

Notes for authors:

- "Goal" and "Done when" are the two parts that carry the style. A skill with a vague "Done when" is not goal
  oriented, only underspecified.
- Name actions, not tools: "claim the ticket", not a tool name. The capability map resolves it (Q4).
- Use the imperative, explain the reason, and avoid capitalized MUSTs outside Always / Never [3][5].
- Include one short worked example only if the output format is not obvious. Examples shape behaviour strongly [3].

### Template B: strict procedure (for fragile or ordered work)

````markdown
---
name: <verb-noun>
description: <What it does and when to use it. Say it is a fixed procedure if that helps triggering.>
---

# <Title>

## Goal
<The outcome, in a sentence. A strict procedure still starts with why.>

## Before you start
- <Preconditions that must hold. If one fails, stop and <do what>.>

## Procedure
Copy this checklist and tick each item as you complete it:

- [ ] 1. <Action, naming the capability, not the tool.> <Reason in a clause.>
- [ ] 2. Run `scripts/<name> <args>`. Expect: <exact output>. If it prints anything else, stop and <do what>.
- [ ] 3. <Irreversible step.> Requires <approval>. Do not <shortcut>.
- [ ] 4. Verify: run `scripts/<check>`. It must print `<pass text>`.

## Exact formats
<The literal format, or a pointer to the template or script that emits it. Never paraphrase it.>

## Never
- <Rules that apply at every step, each with a reason.>

## If a step fails
<Which failures stop the run, which are retried once, and what to report.>
````

Notes for authors:

- Every numbered step should be one you can justify by naming the mistake it prevents.
- Put a validator inside the loop: run the check, fix, run again, and proceed only when it passes [1].
- If a step list grows past about ten items, split it into files and tell the model which to read [1].

### Mixed skills

Most real skills are mixed. Use Template A for the body and add a short `## Procedure` or `## Exact formats` section
(from Template B) only for the steps that need it. A skill that is Template B throughout should be asked whether it
is really a script with a short wrapper.

## Surviving tool renames

Q4 is decided: skills name the action, and `references/iris-capabilities.md` maps each action to its tool name per
surface. Anthropic's guide says to use `ServerName:tool_name`. These agree if you apply them in the right place:

- In skills and roles, write the **action** ("tick a criterion with its evidence"), and link the capability map.
- In the capability map, and in any script, use the **fully qualified tool name** for each surface.
- Goal-oriented text is naturally more rename-proof because it names outcomes. Step-by-step text is rename-proof only
  when its steps follow the same rule.
- The Q4 CI check (tool names against a stored `tools/list` snapshot) applies to both styles.

## Other rules that carry over from the design

- **Description is the trigger.** Third person, what it does and when to use it, specific key terms, under the
  300-character lint cap (Q3 default) [1].
- **Self-contained directory, one level of references** [1].
- **No environment-specific content in the source** (X1). Write for templates: use placeholders for the ticketing
  system, git host and gateway rather than a name. The lint blocks employer and home-specific terms.
- **No stale facts.** The lint list in the design applies to the guide's own examples too.
- **Do not add what the model already knows.** Cut definitions, library tutorials and general advice [1].
- **Names.** Lowercase, hyphens, descriptive, consistent; a gerund or action form [1].
- **Time-sensitive facts** go in a dated "old patterns" section or are left out [1].

## Skills adapted from an external source

When a skill is adapted from something external (a public repo, a marketplace listing, a gist, a post), record where it
came from **and which state was reviewed**, so a later review can diff against exactly what was seen and not whatever
upstream has since become. A source URL alone hides the divergence: upstream restructures, and nothing shows it.
(Origin: ai-skills PR 904, found in a review of `grill-me`, whose upstream had since split into a wrapper and a
separate skill.)

- Put the record in `skills/<name>/provenance.yaml`, not in `SKILL.md`: skills keep the Agent Skills frontmatter
  (`name`, `description`) only. The file holds three required lines: `source` (https URL), `ref` (a tag, release or
  commit that does not move, never `main` or `latest`) and `date` (ISO `YYYY-MM-DD`, the day it was reviewed).
- Prose about what was kept and changed goes in `references/provenance.md` when the adaptation is substantial.
- If the source has a license that requires credit, say so in that prose and keep the license text with the skill.
- `scripts/lint_provenance.py` enforces the file (tests: `python3 -m unittest discover -s tests`). It fails on a
  record missing `ref` or `date`, a moving `ref`, a bad date, or provenance keys in frontmatter.

Differs from ai-skills PR 904, on purpose: there `adapted_ref` and `adapted_date` were optional extras in a
frontmatter `metadata` map, so older skills stayed valid. This repo starts with no adapted skills and a
`name`-and-`description`-only rule, so all three fields are required and live in the sidecar file.

## Testing the choice

A skill earns its place by a test, not by an argument.

1. Write scenarios with an answer a script can check. Include one where the right action is to stop, and one with nothing
   to find.
2. Run each scenario three ways: the current skill, a short version (goal, limits, the words to use), and no skill. Use
   each model the skill will run on, three runs each, because single runs mislead.
3. Decide by a rule set before the runs:
   - The short version does as well as the current one: ship the short one.
   - No skill does as well as the short version: retire the skill.
   - Only a clear flip counts: 3 of 3 runs against 0 or 1 of 3. Then compare cost and time.
4. Read every failed run before counting it. The scenario may be wrong, not the model.
5. Say what the test did not cover. Runs without tools test the text only, not whether the skill finds files or loads at
   the right moment.

For a skill with a scenario file in `evals/`, `scripts/skill_fixtures.py` runs it.

Results, 26 Dec 2026 to 2 Jan 2027, on Opus 5.6 and Sonnet 5.6:

| Skill | Words tested | Short version | Result |
| --- | --- | --- | --- |
| `groom` | about 3,100 | 1,096 | The short version did as well or better on both models, and replaced it. |
| `comment-check` with its policy | about 1,490 | about 600 | Tested 2 Jan 2027. Both passed 90 of 90 runs, no skill 64. The short version replaced it. |
| `morning` | 1,431 | 647 | Tested 2 Jan 2027. The short version passed 114 of 114 runs, the longer one 113, no skill 6, because nothing else names the searches or the line formats. The short version replaced it. The tested text was 624 words; a later sentence takes the due report off compact rows and was not run on models. |
| `iris-tickets` | 407 | 89 | The short version passed 16 of 18 runs on both models, the longer one 15, no skill 3 or 4. The skill was rewritten, with rules agents had missed. |
| `code-review` | 1,102 | about 200 | All three did the same on small changes, and no skill cost about half as much as the longer text. Retired. |
| `update-risk-evaluation` | 958 | 485 | Tested 2 Jan 2027. The short version passed 84 of 84 runs, the longer one 79, no skill 32. The short version replaced it, after a first draft failed on Sonnet and two lines were rewritten. |
| `writing-for-agents` | about 2,190 | 397 | The short version passed 60 of 60 runs, the longer one 59, no skill 57. The short version replaced it. Without the skill only one scenario failed, on Sonnet, so the skill adds little. |

## Review checklist for a skill PR

- [ ] Description is third person, says what and when, and is under the length cap.
- [ ] A "Goal" and a checkable "Done when" exist, or the skill states why it is a strict procedure.
- [ ] Every strict step names the mistake it prevents; padding is removed.
- [ ] Exact formats are literal, or emitted by a script or template.
- [ ] Irreversible or shared actions have an approval and a stop condition.
- [ ] Repeated or checkable steps are scripts, not prose.
- [ ] No tool names outside the capability map; no environment-specific terms; no stale facts.
- [ ] Reasons are given; capitalized MUST is confined to the Always / Never list.
- [ ] Body is under 500 lines; references are one level deep.
- [ ] Tested on each model it will run on, with the scenarios in the PR.
- [ ] If adapted from an external source, `provenance.yaml` has `source`, `ref` and `date` and the lint passes.

## Open questions for Mike

1. **Default style.** Accept goal-first with strict steps only where the rule above says so? (Recommended.)
2. **Strictness for the existing roles.** The roles (`coder`, `groomer`, `pr-reviewer`) are numbered
   procedures. They run unattended against a scope fence, so I would keep their numbered steps and the shared rules
   as they are, and rewrite only when a test shows a gain. Agree?
3. **Evals.** Should every rewritten skill carry scenarios? (Q5 already makes behaviour tests a later ticket.)

## Sources

1. Skill authoring best practices, Anthropic Claude Platform docs.
   <https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices>
2. (Not used. The Agent Skills overview page was not read for this guide; progressive disclosure is taken from source 4.)
3. Prompting best practices, Anthropic Claude Platform docs.
   <https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices>
4. Equipping agents for the real world with Agent Skills, Anthropic Engineering, 16 Oct 2025.
   <https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills>
5. `skill-creator` skill, anthropics/skills repository on GitHub.
   <https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md>
