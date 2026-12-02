# PR review layout

How a pull request review body is written: the layout, the icon key and the severity rows. This file is the source
of truth for the [pr-reviewer](pr-reviewer.md) role, the managed-agents reviewer prompt
(`profiles/managed-agents/agents/pr-reviewer.md`) and PR Review Post in homelab-infra (LAB-1617). Change the format
here, never only in a deploy repo.

**Status:** PR Review Post reading this file from a pinned commit of this repository is the target, not today. Until
the homelab-infra follow-on to LAB-1617 lands, PR Review Post keeps its own copy of the format in
`scripts/post_pr_review.py` and its banner counts only `🔴 Important` and `🟡 Nit`; the "Counted in the banner"
column below is the target it moves to.

Severity **names** still come from each repository's `REVIEW.md` (homelab-infra: Important and Nit; iris: Important,
Practice, Nit and Pre-existing; Important and Nit where a repository defines none). This file fixes only how each one
is written. Do not invent other tags.

## Body layout

The reviewer writes this, top to bottom. PR Review Post draws a colored alert above it from the verdict line and the
counted rows (green `[!TIP]` "✅ Ready to merge · no open findings", or red `[!CAUTION]` "❌ Changes needed · 🔴 1
Important · 🟡 2 Nit"), and adds the footer and the description hash. The reviewer writes neither.

```markdown
**TL;DR:** <one or two plain sentences: what the PR does and what, if anything, must change>

### Findings
| | Finding | Where | Source |
|---|---|---|---|
| 🔴 Important | ... | `path:line` | REVIEW.md: <rule> |
| 🟡 Nit | ... | `path:line` | judgement |
| ✅ Fixed | ... (re-review) | | ticket: criterion 2 |

### Checks
- ✅ static-checks
- ✅ tests: <command and result>
- ⚠️ <anything not run, and why>

### Ticket
- ✅ criterion 1: <short text>
- ⏳ criterion 2: <short text> (after this PR)
- ❌ <unmet criterion>

<details><summary>Details</summary>

- <one point per bullet, a sentence or two each; no paragraphs>
- <a finding's reasoning, or what was checked and how>

</details>

Verdict: ready to merge
```

- `**TL;DR:**` is the first line.
- `### Findings` is a table `| | Finding | Where | Source |`. Each row starts with a severity row prefix (below),
  gives `path:line` and names its Source (below). With no findings, the table has no rows, or the section says `None`.
- `### Checks`: one bullet per check, including the mergeability line (what GitHub says about conflicts and required
  checks).
- `### Ticket`: one bullet per criterion.
- `<details><summary>Details</summary>` ... `</details>`: the longer reasoning, one point per bullet.
- Last, on its own line, exactly one of `Verdict: ready to merge` or `Verdict: changes needed`.
- Checks, Ticket and Details are bullet lists, one item per line, never one long paragraph.
- PR Review Post refuses a body that has some but not all of the `**TL;DR:**` line, `### Findings` and `### Checks`,
  and a body with no verdict line or more than one.

## Source column

Every finding says why it is a finding, so the fixer and the owner do not have to work the rule out again (LAB-1619).
The Source cell is exactly one of these forms, and the finding's line comment names the same Source:

- `<file>: <rule>`: a documented rule, such as `REVIEW.md`, `AGENTS.md` or a role or rules file, and the rule
  quoted or named as that file words it (a heading, a numbered rule or the rule's own words), not paraphrased.
- `ticket: criterion <n>`: an acceptance criterion of the pull request's ticket, numbered from 1 in the ticket's order.
- `judgement`: a call only a reviewer can make. This is the same as the reviewer's `judgement` mark, and the two
  agree: Source `judgement` if and only if the finding is marked `judgement`.

A `✅ Fixed` row keeps the Source the finding had. PR Review Post checks only the required headings, the row prefixes
and the verdict line, so the fourth column needs no change there.

## Severity rows

Each finding row starts with exactly one of these prefixes, written as shown (emoji, one space, name).

| Row prefix | Severity | Counted in the banner | Verdict it allows |
|---|---|---|---|
| `🔴 Important` | Important | yes | changes needed |
| `🟠 Practice` | Practice | yes | changes needed |
| `🟡 Nit` | Nit | yes | changes needed |
| `⚪ Pre-existing` | Pre-existing | yes | changes needed |
| `✅ Fixed` | Fixed (a re-review row for a finding the new head fixed) | no | ready to merge |

`Verdict: ready to merge` only if no row is open: every row is `✅ Fixed` or there are none (Nits included), every
required check passes, GitHub says it can merge, and every criterion is met or split off. Any counted row means
`Verdict: changes needed`.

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
  "version": 1,
  "required_headings": ["**TL;DR:**", "### Findings", "### Checks"],
  "layout": ["**TL;DR:**", "### Findings", "### Checks", "### Ticket", "<details><summary>Details</summary>", "</details>", "Verdict:"],
  "findings_table_header": "| | Finding | Where | Source |",
  "source_forms": ["<file>: <rule>", "ticket: criterion <n>", "judgement"],
  "rows": [
    {"prefix": "🔴 Important", "severity": "Important", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*🔴\\s*Important\\s*\\|"},
    {"prefix": "🟠 Practice", "severity": "Practice", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*🟠\\s*Practice\\s*\\|"},
    {"prefix": "🟡 Nit", "severity": "Nit", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*🟡\\s*Nit\\s*\\|"},
    {"prefix": "⚪ Pre-existing", "severity": "Pre-existing", "counted": true, "allows": "changes needed", "regex": "^\\|\\s*⚪\\s*Pre-existing\\s*\\|"},
    {"prefix": "✅ Fixed", "severity": "Fixed", "counted": false, "allows": "ready to merge", "regex": "^\\|\\s*✅\\s*Fixed\\s*\\|"}
  ],
  "verdict_regex": "^Verdict: (ready to merge|changes needed)$",
  "verdicts": {"ready to merge": "APPROVE", "changes needed": "REQUEST_CHANGES"}
}
```

Row regexes and the verdict regex are Python `re` patterns used with `re.MULTILINE`. PR Review Post still accepts the
old `Verdict: ready for Michael` during its change-over (LAB-1411); that leniency lives in its script, not here.
