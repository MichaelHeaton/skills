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

## Python docstrings

A docstring is not a `#` comment, so the hook above never reads it, and agents kept writing tracker IDs there
(`"""<ID>: centre-out patterns ..."""`) in test and script modules. `no-tracker-ids-in-docstrings`, beside it in
the hook file, is the same rule for `.py` files: a `pygrep` regex that fails a line that opens a triple-quoted string
(optional leading whitespace, an optional one-letter `r`, `u` or `b` prefix, then three quotes) and has a tracker ID
after it. It uses the same prefix list, so a new tracker space goes into both regexes. `docs/` and generated protobuf
modules (`_pb2.py`, `_pb2_grpc.py`) are not checked.

It reads the first line of each docstring only, which is where every reviewer finding of this kind has been. An ID on
a later docstring line passes; the PR reviewer's comment check still flags it.

Known limits: a triple-quoted string that is data, not a docstring, and opens its own line (a fixture, or a message
that must name a ticket) is flagged too; build the ID at run time, or start the string on the line before. A repo
whose existing docstrings already cite IDs fails on the files a change touches, since pre-commit checks whole files:
clean those docstrings in the pull request that turns the hook on.
