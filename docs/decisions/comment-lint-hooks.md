# Comment lint hooks

Decided: the parts of the [comment policy](../../skills/comment-check/policy.md) a pattern can catch are pre-commit
hooks in [.pre-commit-hooks.yaml](../../.pre-commit-hooks.yaml), beside `no-tracker-ids-in-comments`
([tracker IDs in comments](tracker-ids-in-comments.md)). Every repo that runs this repo's shared hooks gets them.
The parts that need judgement, such as spotting narration or a hidden workaround, stay with the PR reviewer, which
checks each new or changed comment with the comment-check skill against the same policy.

## Why

- Agents read comments as rules and use them to justify workarounds, so comments cause more trouble than they are
  worth. Code says what it does; git history says why it changed; rules live in governing docs and checks.
- A check catches every repeat; a reviewer finding costs a review round each time. Whatever a regex can catch is a
  hook, so the reviewer spends its rounds on judgement.
- One policy file, read by reference, means the coder that writes comments and the reviewer that checks them never
  work from two copies that drift.

## The regex hooks

These four are `pygrep` hooks with the same comment-marker rule, file types and `docs/` exclusion as
`no-tracker-ids-in-comments`. All but the TODO hook match case-insensitively.

- `no-criterion-labels-in-comments`: "Criterion" or "Criteria" followed by a number. A label pointing at a ticket's
  acceptance criteria means nothing outside the tracker.
- `no-do-not-remove-comments`: "do not remove" or "don't remove" (straight, curly or no apostrophe). The reason it
  must stay belongs in a test or check that fails when it goes.
- `no-dated-decisions-in-comments`: a comment holding both a date (`2026-12-12`, `12 Dec 2026` or `Dec 12, 2026`)
  and a decision word (decided, decision, agreed, chose, chosen, approved). Who decided what, and when, is history:
  git and the tracker hold it, and the decision itself goes to a governing doc.
- `no-todo-comments`: a comment whose first word is `TODO` or `FIXME`, in capitals. The work goes to a ticket, which
  someone triages and closes; a TODO comment has no owner and stays after the work is done or dropped. Only the first
  word counts and the case must match, so a comment that mentions a to-do list, or a name such as `TODOS_URL`, passes.

Known limits: like the tracker-ID hook, they read lines, not syntax, so a comment marker inside a string literal
counts. pygrep matches each line as UTF-8 bytes, so a non-ASCII character such as the curly apostrophe is several
bytes: a regex names it literally (`’`), never as `.`, and the tests match bytes the same way. A date without a
decision word, or a decision word without a date, passes: those need the reviewer. Tests build the flagged phrases at
run time so the test files themselves pass the hooks.

## The name-echo hooks

Added when the policy was tightened to the Google style guides and *Clean Code*: a comment that only restates a
name is the commonest comment the policy deletes, and a script can decide the plainest form of it reliably. Both are
`language: python` hooks (`comment_lint/echo.py`, installed through `pyproject.toml`), because they compare a comment
with the code next to it, which a per-line regex cannot.

- `no-name-echo-comments`: a whole-line comment whose words equal the first name on the next non-blank code line
  (`# Max retries` above `MAX_RETRIES = 3`, `// ParseConfig` above `func ParseConfig`). Same file types and `docs/`
  exclusion as the regex hooks. The comment markers depend on the file type: `#` for shell, Python, Ruby, YAML, TOML,
  config files, Makefiles and Dockerfiles; `//` for the C family, Java, Kotlin, Go, Rust and JavaScript or
  TypeScript; both for HCL, Terraform and ZenScript; `#` (but not `#[`) and `//` for PHP; `--` for Lua and SQL; none
  for SNBT. So a Rust attribute (`#[test]`), a JS private field (`#items`), a C preprocessor line (`#endif`) or a PHP
  attribute is never read as a comment. A test fails if the hook's file types and the marker table drift apart.
- `no-name-echo-docstrings`: a Python function or class whose docstring is one line and whose words equal its name
  (`Get the user.` on `get_user`). Python files only; it parses the file, so a file that does not parse passes.

Both compare words, not text: names split on case, digits and underscores, the articles a, an and the dropped, a
trailing "s" stripped from longer words. Run over the Python standard library they flag a few dozen lines, all real
echoes (for example `# *args` above `args.extend(arg)`), and nothing in skills.

Known limits, by design to keep false positives near zero: an echo with one extra word (`# the max retries value`),
a paraphrase (`Return the user.` on `get_user`), an inline comment, a block or `/* */` comment, a `///` or `//!` doc
comment, a Lua `---` or `--[[` comment, and directives (`# noqa`, `# type:`, `//go:embed`, shebangs) all pass. A
comment followed by another comment passes, so a header block is never read against the code below it.

## Judgement, not lint

These stay with the PR reviewer and the comment-check skill, because a script would either miss most cases or flag
good comments:

- whether a why is non-obvious, or an outside-world fact is true and still current;
- whether a docstring is public API that an outside consumer or a doc generator reads;
- narration that adds words beyond the name, or describes the next block rather than naming it;
- a comment that grants a workaround or records a rule that belongs in a governing doc;
- whether a file header is short and says what the file is for;
- commented-out code: telling code from prose inside a comment needs a parser per language and still guesses wrong
  both ways. A usage example in a public API docstring is code that stays, and an English sentence such as
  `# return early if empty` reads like code. Git keeps the deleted code, so the reviewer asks for it to go.

## Releasing

A new hook reaches other repos only through a tag of this repo, and a Renovate bump of `rev` does not add hook ids,
so each repo adds the new ids when it moves to a tag that has them. `tests/test_self_lint.py` applies every hook's
regex to skills itself, so skills stays clean before its own config pins the new tag.
