# PR review layout

How a pull request review body is written: the layout, the icon key and the severity rows. This file is the source
of truth for the [pr-reviewer](pr-reviewer.md) role, the managed-agents reviewer prompt
(`profiles/managed-agents/agents/pr-reviewer.md`) and PR Review Post in homelab-infra. Change the format
here, never only in a deploy repo.

**Status:** PR Review Post reads this file's [machine-readable block](#machine-readable) at the commit pinned by
`reviewer.skills_sha` in homelab-infra's `gitops/platform/headless-runner/reviewer-runner.yaml`, not at `main`, and
fails closed when it cannot (homelab-infra#3523; see the
[post-pr-review runbook](https://github.com/MichaelHeaton/homelab-infra/blob/main/docs/runbooks/post-pr-review.md#body-layout-lab-1411-lab-1618)).
A change here reaches PR Review Post only when that pin moves. Changing the block's shape needs a `version` PR Review
Post knows (`LAYOUT_VERSIONS` in its `scripts/post_pr_review.py`: 1 and 2 today) and a pin move in homelab-infra
([headless-runner.md § Moving a pin](https://github.com/MichaelHeaton/homelab-infra/blob/main/docs/runbooks/headless-runner.md#switch-back-to-the-routine)).

Severity **names** still come from each repository's `REVIEW.md` (homelab-infra: Important and Nit; iris: Important,
Practice, Nit and Pre-existing; Important and Nit where a repository defines none). This file fixes only how each one
is written. Do not invent other tags.

## Body layout

The reviewer writes this, top to bottom. PR Review Post draws a colored alert above it from the verdict line and the
counted rows (green `[!TIP]` "✅ Ready to merge · no open findings", or with the Nit count when only Nits are open; or
red `[!CAUTION]` "❌ Changes needed · 🔴 1 Important · 🟡 2 Nit"), and adds the footer and the description hash. The
reviewer writes neither.

```markdown
**TL;DR:** <one or two plain sentences: what the PR does and what, if anything, must change>

**Door:** two-way (revert the PR) · **Blast radius:** <word>

**Merge conditions:** access=no · data=no · merge-train=no · irreversible=no

### Findings
| | Finding | Where | Source |
|---|---|---|---|
| 🔴 Important | ... | `path:line` | REVIEW.md: <rule> |
| 🟡 Nit | ... | `path:line` | judgement |
| ✅ Fixed | ... (re-review) | | ticket: criterion 2 |

### Checks
- ✅ passed: static-checks, lint, commits signed
- ✅ tests: <command and result>
- ⚠️ <anything not run, and why>

### Ticket
- ✅ 1 of 3 criteria met
- ⏳ criterion 2: later, <after this PR, or where it is split off to>
- ❌ criterion 3: <what is missing>

<details><summary>Details</summary>

- <a finding with no line in the diff: the reason and what to change>
- <only what nothing above says; at most five bullets of a sentence or two>

</details>

Verdict: ready to merge
```

**Say each thing once.** The table names a finding in one sentence, its line comment holds the reason and the fix (Details
does, for a finding with no line in the diff), and nothing repeats either. The reader wants the verdict, what must change and what is not green; the coder wants the row and
the line comment. (Why: [pr-reviewer-routine.md](../docs/decisions/pr-reviewer-routine.md).)

- `**TL;DR:**` is the first line.
- `**Door:**` comes right under it, after one blank line so it renders as its own line:
  `**Door:** one-way|two-way (<how to undo>) · **Blast radius:** <one word>`. See
  [Door and blast radius](#door-and-blast-radius).
- `**Merge conditions:**` comes right under the Door line, after one blank line, in every review. See
  [Merge conditions line](#merge-conditions-line).
- `### Findings` is a table `| | Finding | Where | Source |`. Each row starts with a severity row prefix (below),
  says what is wrong in one sentence of at most 25 words, gives `path:line` and names its Source (below).
  With no findings, the table has no rows, or the section says `None`.
- `### Checks`: one bullet names everything that passed, one gives the tests the reviewer ran, and each check that is
  failing, pending, missing or not run gets a bullet of its own, and so does a conflict. A gate reported as a commit status
  rather than a check run is named by its context: my-workbench's one gate is `scripts/lint.sh`, reported as
  `ci/woodpecker/pr/checks`, and its signed commits are named beside it.
  skills reports its gates only as the commit statuses `ci/woodpecker/pr/lint` and `ci/woodpecker/pr/checks` (no
  check run). skills asks for
  approval on every pull request, so a status still `Pipeline is pending approval` is not a finding:
  `- ⚠️ ci/woodpecker/pr/checks: waiting for approval (<status link>)`.
  minecraft-modpack-cp-verdant reports its gates only as the commit statuses `ci/woodpecker/pr/pack-validate` and
  `ci/woodpecker/pr/prettier` (no check run), and a failing, pending or missing one is a finding.
  SpecterRealm/minecraft-packforge reports its one gate only as the commit status `ci/woodpecker/pr/checks` (no
  check run), and a failing, pending or missing one is a finding.
- `### Ticket`: `- ✅ all <n> criteria met`, or the count that is met and one bullet for each other criterion.
- `<details><summary>Details</summary>` ... `</details>`: one bullet for each finding with no line in the diff, with the reason
  and what to change, then only what nothing above says, such as a risk that was checked and how it is handled. Leave it out when there is nothing.
- Each line comment gives the severity, why it is wrong, what to change and the Source.
- Last, on its own line, exactly one of `Verdict: ready to merge` or `Verdict: changes needed`.
- Checks, Ticket and Details are bullet lists, one item per line, never one long paragraph.
- PR Review Post refuses a body that has some but not all of the `**TL;DR:**` line, `### Findings` and `### Checks`,
  and a body with no verdict line or more than one.

## Source column

Every finding says why it is a finding, so the coder and the owner do not have to work the rule out again.
The Source cell is exactly one of these forms, and the finding's line comment names the same Source:

- `<file>: <rule>`: a documented rule, such as `REVIEW.md`, `AGENTS.md` or a role or rules file, and the rule
  quoted or named as that file words it (a heading, a numbered rule or the rule's own words), not paraphrased.
- `ticket: criterion <n>`: an acceptance criterion of the pull request's ticket, numbered from 1 in the ticket's order.
- `judgement`: a call only a reviewer can make. This is the same as the reviewer's `judgement` mark, and the two
  agree: Source `judgement` if and only if the finding is marked `judgement`. The review has no other place for the
  mark: any other Source means `checkable`.

A `✅ Fixed` row keeps the Source the finding had. PR Review Post matches finding rows by their prefix only and does
not read `findings_table_header` or `source_forms`, so the fourth column needs no change there and no new `version`.

## Prevention line

A finding row with a prevention ticket ends with the ticket and how often its cause has come back, so the owner
sees which causes recur most:

```text
| 🟡 Nit | ... `[missing-test / coder-hook]` prevent: ABC-12 (new) | `path:line` | judgement |
| 🔴 Important | ... `[doc-drift / coder-hook]` prevent: ABC-7 (repeat 4) | `path:line` | REVIEW.md: <rule> |
```

- `(new)`: the reviewer filed the ticket in this round, because no open ticket had the same class and check.
- `(repeat <N>)`: the cause already had a ticket, so the reviewer commented on it and linked it instead of filing
  another. `<N>` is the number of pull requests that ticket records, this one included.

The reviewer's ticket comment carries the same entries on its prevention line, for example
`prevention ABC-12 (new), ABC-7 (repeat 4)`. PR Review Post does not read this suffix, so it needs no new
`version`.

## Door and blast radius

Every review says how reversible the change is, on the `**Door:**` line under the TL;DR. The two kinds map
to Iris `risk_recovery`:

| Door | Means | Iris `risk_recovery` |
|---|---|---|
| two-way | Undone by reverting the PR, or by a simple fix. | `auto_revert`, `manual_fix` |
| one-way | Needs a backup restore, or cannot be undone: destroy or replace of live resources, data migrations, deleted history, secrets rotated, external sends. | `backup_restore`, `unrecoverable` |

- In the brackets, say how to undo it: `revert the PR`, `fix forward`, `restore from <backup>`, `cannot be undone`.
- **Blast radius** is one word for what breaks if it goes wrong, for example `none`, `docs`, `agents`, `ci`, `repo`,
  `service`, `cluster`, `network`, `data`.
- A one-way door with no rollback step or approval note in the PR or its ticket is a `🔴 Important` finding: class
  `other` unless one fits, and the finding says "one-way door". A one-way door that has its note is only stated on the
  line, not a finding.
- A repository's `REVIEW.md` still wins where it says more (homelab-infra: destructive UniFi or Portainer changes
  without an approval note).
- PR Review Post reads this line with `door_regex` from the [machine-readable block](#machine-readable): when the
  body's Door line says `one-way`, both banner alerts end with "🚪 One-way door" (homelab-infra#3523). It
  does so only once the `reviewer.skills_sha` pin is at or after skills#64, the change that added this line;
  an older pin shows no door.

## Merge conditions line

Every review answers four conditions on one line that a script can read. The line has all four, in this order, each
answered `yes` or `no`:

What each name covers is written once, in [at-stake](../rules/at-stake.md). Read it there, and answer `yes` when the
pull request meets that condition:

| Name | Condition in the rule |
|---|---|
| access | 1 `access` |
| data | 2 `data` |
| merge-train | 3 `merge` |
| irreversible | 4 `revert` |

- When unsure, answer yes.
- A `one-way` Door line means `irreversible=yes`. A change that needs a fix beyond the revert is `yes` too, even
  behind a `two-way` door.
- A review has exactly one such line, and nothing else on it: no reason and no note. A reason goes in Details.
- The format is `merge_conditions_regex` in the [machine-readable block](#machine-readable). PR Review Post does not
  read it, so it needs no new `version`. A script that reads the line refuses a body with no match or more than one.

## Severity rows

Each finding row starts with exactly one of these prefixes, written as shown (emoji, one space, name).

| Row prefix | Severity | Counted in the banner | Verdict it allows |
|---|---|---|---|
| `🔴 Important` | Important | yes | changes needed |
| `🟠 Practice` | Practice | yes | changes needed |
| `🟡 Nit` | Nit | yes | ready to merge |
| `⚪ Pre-existing` | Pre-existing | yes | changes needed |
| `✅ Fixed` | Fixed (a re-review row for a finding the new head fixed) | no | ready to merge |

`Verdict: ready to merge` only if every row is `🟡 Nit` or `✅ Fixed` or there are none, every required check passes,
GitHub says it can merge, and every criterion is met or split off. Any `🔴 Important`, `🟠 Practice` or
`⚪ Pre-existing` row means `Verdict: changes needed`. A failing, pending or missing required check, a conflict and an
unmet criterion are never a Nit. A status a review file says is normal at review time, and `agent-review` itself, do
not count against the verdict.

A nit-only approval does not drop the Nits, and it starts no coder: the pull request can land as it is and PR Review
Sweep writes the Nits on its ticket. The reviewer marks anything that must be fixed before the merge as Important. On a
pull request by the coding-agents App, a coder that pushes for another reason (a changes-needed review, a failed check
or a conflict) fixes the open Nits in that same push. Each `🟡 Nit` row's Where cell names, in backticks, every file its
fix may touch.

## Icon key

- 🔴 Important, 🟠 Practice, 🟡 Nit, ⚪ Pre-existing: finding severities.
- ✅ done, passed or fixed.
- ⚠️ not checked.
- ⏳ later (after this PR).
- ❌ missing or unmet.

Color comes from the alert and the emoji; LaTeX `$\color{}$` text does not render in every view.

## Machine-readable

A deploy script reads this block, not the prose above. It is JSON (valid YAML too) so a standard-library script
parses it with `json.loads`. Keep it in step with the prose: `scripts/tests/test_pr_review_layout.py` fails when they
differ.

```json
{
  "version": 2,
  "required_headings": ["**TL;DR:**", "### Findings", "### Checks"],
  "layout": ["**TL;DR:**", "**Door:**", "**Merge conditions:**", "### Findings", "### Checks", "### Ticket", "<details><summary>Details</summary>", "</details>", "Verdict:"],
  "findings_table_header": "| | Finding | Where | Source |",
  "source_forms": ["<file>: <rule>", "ticket: criterion <n>", "judgement"],
  "rows": [
    {"prefix": "🔴 Important", "severity": "Important", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*🔴\\s*Important\\s*\\|"},
    {"prefix": "🟠 Practice", "severity": "Practice", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*🟠\\s*Practice\\s*\\|"},
    {"prefix": "🟡 Nit", "severity": "Nit", "counted": true, "allows": "ready to merge", "regex": "^\\|\\s*🟡\\s*Nit\\s*\\|"},
    {"prefix": "⚪ Pre-existing", "severity": "Pre-existing", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*⚪\\s*Pre-existing\\s*\\|"},
    {"prefix": "✅ Fixed", "severity": "Fixed", "counted": false, "allows": "ready to merge", "regex": "^\\|\\s*✅\\s*Fixed\\s*\\|"}
  ],
  "door_regex": "^\\*\\*Door:\\*\\* (one-way|two-way) \\(.+\\) · \\*\\*Blast radius:\\*\\* \\S+$",
  "doors": {"two-way": ["auto_revert", "manual_fix"], "one-way": ["backup_restore", "unrecoverable"]},
  "merge_conditions_regex": "^\\*\\*Merge conditions:\\*\\* access=(yes|no) · data=(yes|no) · merge-train=(yes|no) · irreversible=(yes|no)$",
  "verdict_regex": "^Verdict: (ready to merge|changes needed)$",
  "verdicts": {"ready to merge": "APPROVE", "changes needed": "REQUEST_CHANGES"}
}
```

Row regexes and the verdict regex are Python `re` patterns used with `re.MULTILINE`. PR Review Post still accepts the
old `Verdict: ready for Michael` during its change-over; that leniency lives in its script, not here.
