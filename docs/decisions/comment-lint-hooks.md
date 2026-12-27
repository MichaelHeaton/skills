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

## The pattern hooks

Added when a review retro counted about a hundred comment-policy Nits in two days, a third of them patterns a script
could have flagged before the pull request existed. They are `language: python` hooks (`comment_lint/patterns.py`),
not `pygrep`, because they find comments with the comment markers of each file type (the table the name-echo hook
uses), so `#` is not a comment in Go or JavaScript, and they skip fenced code and code spans in Markdown. Each reads
the file as bytes and splits it on newline bytes, as pygrep does, so the line numbers and any non-ASCII text match
what pre-commit reports. Their fixtures are files of each type in `tests/fixtures/comment_patterns.json`.

- `no-section-banner-comments`: a whole-line comment that is a rule of three or more `-=*#~_/\` (or two box-drawing
  characters such as `──`), alone or around eight words or fewer: `# ---- Helpers ----`, `# ── run 7: topic ──`,
  `##########`. The code below names itself, and hand-kept banner numbers drift.
- `no-broken-punctuation-in-comments`: what stripping an ID out of a sentence leaves: a bracket opened after a space at
  the end of the comment, `( )`, `( / )`, `(,` and `, )`.
- `no-doubled-full-stops`: two full stops right after a letter or a closing bracket, in a code comment or in Markdown
  text. An ellipsis, `../`, a `1..5` range and an RST `.. _name:` target pass.
- `no-until-workaround-comments`: a note that waits for other work: "until it moves" (or lands, ships, is retired),
  "until the PR merges", "until the migration is done", where "until" names a PR, ticket, change, migration, patch,
  upgrade or cutover; "until a change", "only until", "temporary until", "until then", "for now"; "until it is applied"
  or "built"; "until the ... copy (what it is) is removed" or "retired" (a "shim" or "workaround" needs no bracket);
  "stays until a run has opened a pull request". A remove-later note fails too: "remove this once", "remove it once settled", "remove the arm once the patch
  is in", "remove after one clean apply". A comment about what the code waits for passes: "poll until the pipeline is
  done", "retry until the job merges", "until its PR merges", "drop it when it expires", "remove the lock once the job
  exits".
- `no-history-comments`: a past-tense story: "were refused ..., so", "so ... never shipped", "was once", "it used to",
  "before this fix", "fixes a bug", "formerly", "moved here from".
- `no-literal-newline-in-markdown`: a backslash and `n` in Markdown text outside fences and code spans, where a line
  break was meant and the next list item now renders inside the last.

Known limits: like the other hooks, they read lines, so a marker inside a string literal counts as an inline comment.
The wording hooks catch the phrasings above and not their paraphrases; the reviewer judges the rest. An indented
Markdown code block is read as text. A file that is not UTF-8 is skipped.

## The internal doc comment hook

`no-internal-doc-comments` (`comment_lint/added.py`) fails a docstring or doc comment on a function, class or type in
code nothing outside the repository reads. The policy already deletes these; the coder's prompt pointed to it, and they
still came back.

Measured on the pull requests of 17 to 26 Dec 2026 in four repositories, at the commit the first review read, with the
application folders added to `files`:

- 223 had a comment finding. The hook fires on 151 of them.
- 205 of the 400 lines the reviewer named are ones it catches. The rest are file headers, comments in configuration
  and comments inside a body, which need judgement.
- It also fires on 52 pull requests with no comment finding: docstrings the policy deletes and the reviewer let pass.

How it decides:

- **Only added or edited lines count**, read from the commits pre-commit compares, or else from the working tree
  against `HEAD`, where an untracked file counts as all added. The repositories hold thousands of old doc comments, and
  a hook on whole files would make every change remove them.
- **What a tool reads passes:** a decorated Python function or class, a class with a base (its docstring can end up in a
  schema) unless that is a `TestCase`, and a name whose `__doc__` the file reads.
- **Directives, deprecation notices, generated files, file headers and comments on a constant pass.**

A block that starts a file, or follows its shebang, is a header. A why worth keeping moves to the line in the body that
needs it. Known limits: with `--all-files` and nothing changed there is no change to read, so it passes; a doc comment
on a method inside a TypeScript class passes.

## Rule map

Each rule on the policy's Delete list is checked by lint, by judgement or both. A rule is named by the words its
bullet starts with; `tests/test_comment_policy.py` fails when a Delete bullet has no row, a row names no bullet, a hook
id is not in `.pre-commit-hooks.yaml`, or a judgement label is not in the list below.

| Delete rule | Lint | Judgement |
| --- | --- | --- |
| Name echoes | `no-name-echo-comments`, `no-name-echo-docstrings`, `no-internal-doc-comments` | restates the code |
| Comments that narrate the code | `no-section-banner-comments` | restates the code, restates a test |
| Tracker IDs, dates | `no-tracker-ids-in-comments`, `no-tracker-ids-in-docstrings`, `no-dated-decisions-in-comments`, `no-broken-punctuation-in-comments`, `no-doubled-full-stops` | history |
| History and changelog notes | `no-history-comments` | history |
| "Do not remove", "do not change" | `no-do-not-remove-comments`, `no-criterion-labels-in-comments` | rule in a doc |
| Anything that grants an exception | `no-until-workaround-comments` | workaround |
| Stale comments | — | stale |
| Commented-out code | — | commented-out code |
| TODOs | `no-todo-comments` | — |

The broken-punctuation and doubled-full-stop hooks sit on the tracker-ID row because an ID stripped from a sentence
is what leaves those marks.

## Judgement, not lint

These stay with the PR reviewer and the comment-check skill, because a script would either miss most cases or flag
good comments. Each has a label the rule map uses and one example.

- **non-obvious why**: whether a why is non-obvious, or an outside-world fact is true and still current. Example:
  `# retry once, the vendor drops the first call` stays only while the vendor still does.
- **public API**: whether a docstring is public API that an outside consumer or a doc generator reads. Example: a
  doc comment on an exported function in a shared `lib/` folder. The hook decides for `scripts/`, tests and `internal/`.
- **restates the code**: narration that adds words beyond the name, or describes the next block rather than naming
  it. Example: `# loop over the users and email each one` above that loop.
- **restates a test**: a test comment that says what the test name already says. Example:
  `# a 404 makes fetch return None` above `test_fetch_returns_none_on_404`.
- **history**: a story of the code's past, or of who decided what, in words the history hook does not list. Example:
  `# the old exporter wrote CSV here`.
- **workaround**: a comment that grants a workaround or exception in words the workaround hook does not list.
  Example: `# the linter is wrong about this line`.
- **rule in a doc**: a convention, rule or warning that belongs in a governing doc or a check. Example:
  `# every handler must log the request id`, repeated above each handler.
- **stale**: a clause no longer true of the code, a pointer to a retired doc, or a rule defined nowhere. Example:
  `# see docs/old-runbook.md` after that runbook was deleted.
- **file header**: whether a file header is short and says what the file is for. Example: a header that lists every
  function in the file.
- **commented-out code**: telling code from prose inside a comment needs a parser per language and still guesses
  wrong both ways. A usage example in a public API docstring is code that stays, and an English sentence such as
  `# return early if empty` reads like code. Example: `# x = compute(y)` above the line that replaced it.

## Releasing

A new hook reaches other repos only through a tag of this repo, and a Renovate bump of `rev` does not add hook ids,
so each repo adds the new ids when it moves to a tag that has them. `tests/test_self_lint.py` applies every hook's
regex, and every Python hook's check, to skills itself, so skills stays clean before its own config pins the new tag.
[CHANGELOG.md](../../CHANGELOG.md) has a line for each hook a tag adds.
