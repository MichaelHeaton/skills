# Changelog

The pre-commit hooks other repos pin by tag. A Renovate bump of `rev` does not add hook ids: a repo adds the ids a
tag brings when it moves to that tag. Why each hook exists, and what it leaves to the reviewer:
[docs/decisions/comment-lint-hooks.md](docs/decisions/comment-lint-hooks.md).

## v0.9.0

- `no-internal-doc-comments`: new. Fails a docstring or doc comment on a Python, Go, TypeScript, JavaScript or Vue
  function, class or type in a scripts, tests, internal or cmd folder, or in a test file. It reads only the lines the
  change adds or edits, so an old one passes until someone edits it. Override `files` to add folders, such as `app/src`.
  Why and its limits: [docs/decisions/comment-lint-hooks.md](docs/decisions/comment-lint-hooks.md).

## v0.8.0

- `no-until-workaround-comments`: also fails "remove it once settled", "remove ... once the patch (or PR, fix, change) is
  in", "remove after one clean apply (or run, deploy)", "until it is applied (or built)", "until the ... copy (what it is) is
  removed (or retired)" (a "shim" or "workaround" needs no bracket) and "stays until ... has opened a pull request". A
  file that holds such a note fails once a change touches it, so clean it in the pull request that moves `rev`.

## v0.7.0

- `no-tracker-ids-in-comments` and `no-tracker-ids-in-docstrings` also fail the HLB, HOM and MWB tracker prefixes. A
  file that still cites one fails once a change touches it, so clean it in the pull request that moves `rev`.
- `no-tracker-ids-in-docstrings`: new. Fails a tracker ID on the line that opens a triple-quoted string in a `.py`
  file, the first line of a docstring, which `no-tracker-ids-in-comments` does not read. Same tracker prefixes; `docs/`
  and protobuf `_pb2.py` files are skipped. Why and its limits:
  [docs/decisions/tracker-ids-in-comments.md](docs/decisions/tracker-ids-in-comments.md).

## v0.6.0

- `ruff-python-lint`: new. Runs ruff 0.16.9 with the F (pyflakes), I (import order) and ARG (unused argument) rules and
  a 120-column line length, all passed on the command line, so a repo needs no ruff config. Formatting is left out:
  `ruff format` would rewrite large parts of an existing repo. Why and how to turn it on:
  [docs/decisions/python-lint-hook.md](docs/decisions/python-lint-hook.md).

## v0.5.0

- `doc-paths-exist`: new. Fails a Markdown relative link or backticked repo path that does not exist. Mark an example
  with `<!-- doc-refs: ignore -->` on its line or the line above, or list it in `.doc-refs-allow`.
- `doc-make-targets-exist`: new. Fails a `make <target>` in a Markdown code span or fenced block when the root Makefile
  has no such target.
- `check-scripts-wired-in`: new. Fails a `scripts/check_*.py` that no file in `.woodpecker/` or `.github/workflows/`
  names. Override `files` to check another pattern.
- `changelog-date-order`: new. Fails a dated bullet under a Change log heading that breaks the order its section's other
  entries follow.
- `markdown-list-structure`: new. Fails a blank line inside an otherwise tight list, and a numbered list that starts past
  1 or skips or repeats a number.
- `runbook-template-headings`: new. Fails a runbook, by default a file in the runbooks folder under docs, that lacks a
  heading its nearest `TEMPLATE.md` has. Override `files` for another folder.

## v0.4.0

- `no-section-banner-comments`: new. Fails a whole-line comment that is a decoration rule, alone or around a few
  words (`# ---- Helpers ----`, `# ── run 7: topic ──`).
- `no-broken-punctuation-in-comments`: new. Fails an empty or unclosed bracket, or `, )`, left in a comment when an
  ID is stripped from it.
- `no-doubled-full-stops`: new. Fails two full stops after a word in a code comment or in Markdown text.
- `no-until-workaround-comments`: new. Fails a note that waits for other work ("until it moves", "for now",
  "remove this once").
- `no-history-comments`: new. Fails a story of what the code used to do or the bug behind a change.
- `no-literal-newline-in-markdown`: new. Fails a literal backslash-n in Markdown text outside code.
- Every Delete rule in the comment policy is mapped to its hooks or to the reviewer's judgement list, and a test fails
  when one is missing.

## v0.3.0

- `no-todo-comments`: new. Fails a comment that starts with TODO or FIXME.
- `no-name-echo-comments`: new. Fails a whole-line comment whose words are the name on the next code line.
- `no-name-echo-docstrings`: new. Fails a Python one-line docstring whose words are its function or class name.

## v0.2.0

- `no-criterion-labels-in-comments`, `no-do-not-remove-comments`, `no-dated-decisions-in-comments`: new.

## v0.1.0

- `no-tracker-ids-in-comments`: the first hook.
