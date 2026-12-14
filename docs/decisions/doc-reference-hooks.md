# Doc reference hooks

Three pre-commit hooks that fail when a Markdown file or a pipeline names something the repository does not have. Code:
[comment_lint/docrefs.py](../../comment_lint/docrefs.py). Tests: [tests/test_doc_refs.py](../../tests/test_doc_refs.py).

## Why

In the review retro of 11 to 13 Dec 2026 about 60 of roughly 300 Nits were docs that no longer matched the head: a
link, a path or a `make` target that was not there, and a new `scripts/check_*.py` that no pipeline ran. A script
can decide those; whether the prose is still true stays with the reviewer.

## The hooks

- `doc-paths-exist` reads `.md` files. It fails a relative link or image (`[text](docs/a.md#part)`) whose target is
  missing, and a backticked token that looks like a repo path: it contains `/` and ends in a known extension
  (`md py yaml yml json toml sh tf tfvars go js ts txt cfg ini hcl j2 sql xml html css csv lock mk`), or it contains
  `/` and starts with a top-level folder of the repo. A link resolves the way GitHub renders it: from the doc's
  folder, or from the repo root when it starts with `/`. A backticked path is not rendered, so it also resolves from
  each folder above the doc and from the repo root, which lets a skill name a file in its own references folder from the skill folder.
  Fenced code, URLs, anchors and tokens with a space, `*`, `<`, `{` or `$` are not read. A `:12` or `#L12` suffix is dropped first.
- `doc-make-targets-exist` fails a `make <target>` in a code span or a fenced block when the root Makefile (`Makefile`,
  `makefile` or `GNUmakefile`) has no such target, or there is no Makefile. Only a `make` that starts the span, the
  line or a command after `&&`, `||`, `;` or `|` counts, so prose such as "make sure" never matches. Flags and
  `VAR=value` words are skipped, and so are the prose words `sure`, `sense`, `it`, `the` and a few more, which
  keeps a fenced "make sure ..." line quiet.
- `check-scripts-wired-in` fails a file its `files` pattern matches (default `^scripts/check_[^/]*\.py$`) whose file
  name or path no file under `.woodpecker/` or `.github/workflows/` contains. A consumer overrides `files` in its
  `.pre-commit-config.yaml` for another pattern.

## Allowing an example

- `<!-- doc-refs: ignore -->` on the line, or the line above, silences both Markdown hooks for that line.
- `.doc-refs-allow` at the repo root lists paths (fnmatch patterns) and `make <target>` lines that are named on
  purpose, with `#` comments. Use it for files in other repositories and for layouts a design describes before they
  exist.

## In this repo

The file lists in `tests/test_doc_refs.py` (`SELF_EXCLUDE`) skip the vendored skills, which describe their consumer's
agents and adr doc folders, each skill's provenance and adaptation notes, and `docs/inventory/`, which
inventories a retired repository. `tests/test_doc_refs.py` runs the hooks on this repo's own Markdown and pipeline
files, so skills stays clean before its `.pre-commit-config.yaml` pins a tag that has them.

## Limits

An unquoted path in prose and a link in reference style (`[text]: path`) are not read. A path that exists only in
another repository must be allowed by hand. The wired-in check matches a file name anywhere in a pipeline file,
comments included, so it says a pipeline names the script, not that the step runs. The name must stand alone: `pre_check_x.py` or `check_x.pyc` does not name `check_x.py`. A target defined in an `include`d makefile reads as missing, because `make_targets()` reads only the root Makefile.
