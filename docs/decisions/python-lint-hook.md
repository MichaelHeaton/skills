# Python lint hook

One pre-commit hook, `ruff-python-lint`, for Python slips a linter finds and the reviewer kept finding by hand. Hook
definition: [.pre-commit-hooks.yaml](../../.pre-commit-hooks.yaml). Tests:
[tests/test_ruff_lint.py](../../tests/test_ruff_lint.py).

## Why

A review retro showed repos with no Python style lint, so each of these came back as a review Nit and cost a coder
round: an unused import or an f-string with no placeholder, import order, PEP 8 spacing, and a function parameter that
nothing reads after a code path was removed.

## What it checks

ruff 0.16.9, pinned in the hook, with three rule sets:

- `F` (pyflakes): unused imports and variables, f-strings with no placeholder, undefined names.
- `I` (import order): unsorted or unformatted import blocks, at a 120-column line length.
- `ARG`: a function or lambda argument nothing reads. A name that starts with an underscore is exempt, so an argument a
  callback signature forces is renamed `_name` rather than removed.

The rules are passed on the command line, so a repo needs no ruff config, and they win over a repo's own ruff
`select`. skills states the same rules in [pyproject.toml](../../pyproject.toml) so an editor agrees with the hook; a
test fails if the two differ.

Formatting is left out. `ruff format` would rewrite large parts of an existing repo, and the PEP 8 spacing slips the
`E` and `W` rule sets would catch are not in this first set; both can be added later as their own hooks.

## Turn it on in another repo

1. Move `rev` in `.pre-commit-config.yaml` to v0.6.0 or later and add `- id: ruff-python-lint` under the skills repo's
   `hooks:`.
2. Run `pre-commit run ruff-python-lint --all-files` and `ruff check --fix` (same rules, `--select F,I,ARG
   --line-length 120`) and fix the rest by hand.
3. Land the whole-tree cleanup in one pull request together with the hook. A hook that runs only on changed files
   makes every later PR clean up old hits in the files it touches, which is the cost a repo-wide cleanup of tracker ids showed.

Each repo does this in its own ticket and its own pull request.

## In skills

[.pre-commit-config.yaml](../../.pre-commit-config.yaml) runs the hook as a local `ruff` hook that reads
[pyproject.toml](../../pyproject.toml), because the pinned skills tag does not have the shared hook yet. The lint
pipeline runs it on every file with `pre-commit run --all-files`.
