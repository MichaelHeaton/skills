# No tracker IDs in code comments

Decided: code and config comments state the fact or the reason itself, never a pointer into the tracker. The
`no-tracker-ids-in-comments` hook in [.pre-commit-hooks.yaml](../../.pre-commit-hooks.yaml) enforces it in every
repo that runs this repo's pre-commit hooks.

## Why

- Git and the tracker already hold the history. `git log` and `git blame` lead from a line to its commit, and the
  commit or PR names the ticket. A comment that repeats the ID adds nothing they don't.
- A repo stands on its own. A reader without tracker access, or after a ticket is closed, moved or renamed, can't
  follow the ID, so the comment tells them nothing.
- Agents copy what they see. A comment that cites a ticket teaches the next agent to cite tickets, and the PR
  reviewer then spends a round on it. It was the largest single group of review findings, so it became the first
  shared lint rule: a script catches it before a reviewer has to.

Ticket links belong in tickets, PR descriptions, commit messages and chat
([standing rules](../../rules/standing-rules.md)).

## How the hook works

It is a `pygrep` hook: one regular expression, no code, run on each line of code and config files (Python, Go,
shell, YAML, TypeScript, JavaScript, Terraform, SNBT, SQL, Dockerfiles, Makefiles, `.tmpl` and `.j2` templates,
`.cfg`, `.ini` and `.conf` files, and similar). Markdown and anything under `docs/` are not checked, since prose may
name tickets where a link is the point.

A line fails when a comment marker (`#`, `//`, `-- `, `/*`, or a `*` that starts the line) begins the line or follows
whitespace, and a tracker ID comes after it, so `https://...`, `--flag` and `"#anchor"` in a string do not count. The
prefixes are listed in the hook's regex; there is no per-repo settings file, by design, until a second setup needs
one. To add a tracker space, add its prefix to the regex.

Known limit: the hook reads lines, not syntax, so a comment marker inside a string literal (`"see # <ID>"`) is
flagged too. Reword the string, or build the ID at run time in tests.
