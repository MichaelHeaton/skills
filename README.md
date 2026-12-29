# skills

## Glossary

[GLOSSARY.md](GLOSSARY.md) is the master glossary: one meaning for each term, for people and agents. How entries are written: [skills/domain-modeling/GLOSSARY-FORMAT.md](skills/domain-modeling/GLOSSARY-FORMAT.md). Checked by `python3 -m unittest scripts.tests.test_glossary`.

## Standing rules

[rules/standing-rules.md](rules/standing-rules.md) is how work is done in every repo, by people and agents alike. Each line names what enforces it. Lessons go there or into a check, never only into an agent's memory. Checked by `python3 -m unittest scripts.tests.test_standing_rules`.

## At stake

[rules/at-stake.md](rules/at-stake.md) is the `## At stake` part of a code or bug ticket: the four conditions and the exact format. The groom skill, the groomer role and the iris-tickets skill link to it, and `scripts/groom_check.py` checks it.

## Reason classes

[rules/reason-classes.md](rules/reason-classes.md) is the one list of reason classes an agent names when it hands a ticket back (the Go Tickets spec's list, word for word), how the hand-back is written, and the friction note when a class repeats. The groom skill and the groomer and coder roles use it. Checked by `python3 -m unittest scripts.tests.test_reason_classes`.

## Hand steps

[rules/hand-steps.md](rules/hand-steps.md) says when a step becomes a Hand step ticket and which line it starts with. The coder and groomer roles, the coordinator rules, the groom skill and the project templates point to it. Checked by `python3 -m unittest scripts.tests.test_hand_steps_shared_rule`.

## Which machine gets which skill

[manifests/systems.json](manifests/systems.json) flags every skill for `personal`, `work` or both. A deploy reads it and installs only the skills flagged for the machine's system, so a skill reaches a machine because someone put it there, not because it was in the repo. Format and the editing rule: [manifests/README.md](manifests/README.md). Checked by `python3 -m unittest scripts.tests.test_systems_manifest`.

## Gateway-served skills

A skill with `roles` in its front matter is served to people beyond the admins through the gateway's skill tools. It
is named `iris-<name>`, lists its groups as `roles: [group-a, group-b]` (no `roles` means admin-only), carries a
whole-number `version` that goes up on every change, installs on no machine (its `manifests/systems.json` row is
`[]`, it is not in the Claude plugin's `skills` list, and other copies are removed), and names only tools every group
in its `roles` may call. The rules and why: [docs/decisions/gateway-skill-front-matter.md](docs/decisions/gateway-skill-front-matter.md).
The first one is [skills/iris-basics](skills/iris-basics/SKILL.md): create, find, comment on and link Iris tickets.
Tests: `python3 -m unittest scripts.tests.test_gateway_skills scripts.tests.test_skill_iris_basics`.

## Claude plugin

[.claude-plugin/marketplace.json](.claude-plugin/marketplace.json) makes this repo a Claude Code plugin marketplace with one plugin, `skills`, whose root is the repo itself. Its `skills` list names the skills it serves, read in place from `skills/`, so there is no second copy to drift; a skill missing from the list is not served. It has no `version`, so each commit's SHA is the version and every merge reaches the next session. Claude surfaces get it through the claude.ai organization plugin catalog, synced from this repo; skills appear as `skills:<name>`. Check with `claude plugin validate ./`.

## Claude project profiles

`profiles/claude-projects/` holds the shared project-instruction template and one file per Claude project (name, icon, colour, scope, repos, models, instructions), plus the [UI checklist](profiles/claude-projects/_ui-checklist.md). Check with `python3 scripts/claude_projects.py lint`; tests: `python3 -m unittest scripts.tests.test_claude_projects`.

## Skills usage and inventory

[docs/design/skill-usage-and-improvement.md](docs/design/skill-usage-and-improvement.md) is the proposal for logging skill use, judging value and the improvement loop. [docs/skills-inventory.md](docs/skills-inventory.md) lists every skill, role and rule with a last-changed date and a staleness flag.

## Grooming

[skills/groom](skills/groom/SKILL.md) is the Groom lane: it takes one accepted ticket of any type and ends with it groomed, split, handed back with one reason class, or recommended for closing. A person can run it by hand; the role [roles/groomer.md](roles/groomer.md) runs it on code and bug tickets and adds only the agent's scope, access and stops. Tests: `python3 -m unittest scripts.tests.test_skill_groom`; scenarios: `python3 scripts/skill_fixtures.py --skill groom`. [scripts/groom_check.py](scripts/groom_check.py) decides the mechanical checks from saved ticket JSON and the skill runs it first; its tests are `python3 -m unittest scripts.tests.test_groom_check`.
The groom check exits 2 when the ticket lacks `blocked_by`, `waits`, `waiting` or `lease`, or a linked one lacks `blocked_by`.

[skills/groom-project](skills/groom-project/SKILL.md) grooms a whole project: it clears finished and doubled tickets, asks the owner's decisions one at a time, runs the groom skill on each ticket, then reads them as one sequence so gaps between them become tickets. Tests: `python3 -m unittest scripts.tests.test_skill_groom_project`; scenarios: `python3 scripts/skill_fixtures.py --skill groom-project`.

## Update risk evaluation

[skills/update-risk-evaluation](skills/update-risk-evaluation/SKILL.md) evaluates one pending software update: what changes between the two versions, what to mitigate first, a risk rating with reasons and a recommended cook time, posted as one ticket comment. Cook times, risk multipliers and required mitigations are in its `config.json`; `skills/update-risk-evaluation/scripts/update_eval.py` computes the same cook time and checks a comment's fields, for a person or a test. The role [roles/update-evaluator.md](roles/update-evaluator.md) runs the skill read-only (web fetch, ticket read, ticket comment, no shell): it works out the cook time from `config.json` by the rule in the skill's step 5, and puts friction under **Unknown** in its comment because it cannot create tickets. Tests: `python3 -m unittest scripts.tests.test_skill_update_risk_evaluation`.

## Checking in, grilling and closing a chat

Three skills, one for each question a person has about a chat:

- [skills/check-in](skills/check-in/SKILL.md): where does this running chat stand, and what do I still have to answer?
- [skills/grilling](skills/grilling/SKILL.md), typed as `/grill-me`: what have we not thought about in this plan? A "gap analysis" of a plan is this one.
- [skills/session-close](skills/session-close/SKILL.md): wrap up, so the chat can be archived and nothing is lost.

Tests: `python3 -m unittest scripts.tests.test_skill_check_in`.

## Morning brief

[skills/morning](skills/morning/SKILL.md) is Michael's morning brief from Iris: the tickets waiting on him (open, unblocked hand-step tasks plus the shared searches `stuck-or-waiting-on-michael` and `prs-waiting-on-michael`, each ticket once, a source that cannot be read named), then every open ticket that is overdue or due in the next 30 days, read from the shared report `due-next-30-days` by name (overdue first, each with its link, its due date in Mountain time and its days left; one line when nothing is due, and a different line when the report cannot be read). When the morning routine turns a mail into a ticket, its section 3 reads each PDF attachment with the Microsoft 365 connector's `read_resource` and writes the details into the ticket (account numbers masked to the last four), attaches the file only through `iris_files_upload_start` and a PUT of the `?as=file` copy (never inline base64 over about 20 KB), and otherwise links the original mail; an unreadable attachment is named on the ticket with a question for the missing detail. The brief itself stays read only. It is meant to replace the stock claude.ai `morning` account skill; deploying it to the account is done outside this repo (my-workbench deploys skills from here). Eval scenarios: `evals/morning/scenarios.json` and `evals/morning/mail-attachments.json`. Tests: `python3 -m unittest scripts.tests.test_skill_morning`.

## Skill fixture runs

`scripts/skill_fixtures.py` is the QA role's pre-merge check for a skill change ([roles/qa.md](roles/qa.md), section
Skill fixture run): it runs each changed skill's scenarios against the DEMO space and prints `PASS` or `FAIL` per
scenario with the model's output.

Run it on a pull request with `python3 scripts/skill_fixtures.py --pr MichaelHeaton/skills#<n>`, on one skill with
`--skill <name>`, or on changed paths given as arguments. The default runner is `claude -p --tools ''
--strict-mcp-config`: no built-in tools and no MCP servers, so a run cannot reach Iris or any other live system and the
fixture stands in for every tool read. `--runner` replaces it (the prompt on stdin, the output on stdout) and must be
just as closed. Each scenario runs three times by default (`--runs N` changes it) and passes only if every run passes
(single runs mislead). `--dry-run` prints the prompts without running anything. Exit codes: 0 all passed, 1 a
scenario failed, 2 bad arguments, 3 a changed skill has no fixtures (not a pass).

Add scenarios to `evals/<skill>/` as JSON files, each a list of objects: a `name`, an optional `prompt` (the request;
otherwise "Run the skill on the fixture"), the fixture values that stand in for the tool reads the skill makes (for
example `report_rows`), and at least one `expect_*` key, which the model never sees:

- `expect_lines`: lines that must appear in the output, in this order.
- `expect_<anything>_has` / `expect_<anything>_lacks`: strings that must or must not appear.
- `expect_<anything>_max_words`: a number; the output, its `RESULT:` line aside, has at most that many words.
- any other `expect_<key>` (a string, number, list or object): the run must end with a `RESULT: {...}` JSON line
  whose `<key>` equals the value.

A role is tested the same way: `evals/<role>/` scenarios run against `roles/<role>.md` when there is no
`skills/<role>/SKILL.md`, together with the files its frontmatter lists in `reads: [...]`, and a changed `roles/<role>.md` counts as a changed skill once that folder exists
(`evals/coder`, `evals/groomer` and `evals/pr-reviewer` today). A file named `routine.json` there tests the live
routine instead: its scenarios run against `profiles/routines/<role>.md` plus the files that prompt reads
(`ROUTINE_REFERENCES` in the script), and a change to any of those selects the role's scenarios. Name the allowed values of a `RESULT` key in the
scenario's `prompt`, so a correct answer is not failed for its wording.

A skill's frontmatter takes `reads: [...]` the same way, and a change to a listed file selects every skill and role that
lists it. Wherever an output prints a `## At stake` part, the part must
be in the format of [rules/at-stake.md](rules/at-stake.md), or the run fails.

A single string counts as a one-item list for `expect_lines`, `_has` and `_lacks`. A scenario fails unless it has at
least one expectation the output must match (only `_lacks` or `_max_words` keys or empty lists would pass on empty
output). A skill's
unit test in `scripts/tests/` usually reads the same file, so keep the two in step. Tests:
`python3 -m unittest scripts.tests.test_skill_fixtures`.

## Headless runner wrapper

`scripts/run-headless-role.sh` runs one role as `claude -p` on an API key (design: [docs/design/headless-runner.md](docs/design/headless-runner.md)). Role `pr-reviewer` takes `--pr`, `--tool-set` and `--allow-repo` and runs the prompt in `profiles/routines/pr-reviewer.md`. Any other role gets its role file, the coordinator rules and each file the role lists in `reads` as its system prompt. In direct mode with the Iris and reviewer-post settings it is the API reviewer: Iris MCP, a `post_review` tool and the PR data read for it. Tests: `python3 -m unittest scripts.tests.test_run_headless_role`.

## Routine prompts

`profiles/routines/` holds the instructions the claude.ai routines `coder` and `pr-reviewer` read from `main` through their fixed bootstraps. These files are the source of truth: the live routines are deployed from them by a fixed bootstrap. Each routine holds only its bootstrap, [coder.bootstrap.md](profiles/routines/coder.bootstrap.md) or [pr-reviewer.bootstrap.md](profiles/routines/pr-reviewer.bootstrap.md), which clones this repo at `main` and follows the role file, so a merge to `main` is the deploy and each run's comment names the commit it read (`instructions: skills@<sha>`). The coder's prompt holds what every run needs and names the files in `roles/coder-reference/` a run reads when their case comes up; why its rules exist is in [docs/decisions/coder-routine.md](docs/decisions/coder-routine.md). A bootstrap is replaced whole in its routine, never edited in place. Change a prompt here only, never by hand in the routine. Guards: `python3 -m unittest discover -s tests`.

## Pre-commit hooks

[.pre-commit-hooks.yaml](.pre-commit-hooks.yaml) makes this repo a pre-commit hooks repo. Its hooks are the
checkable part of the [comment policy](skills/comment-check/policy.md). Five are regexes (`pygrep`) that fail a code
or config comment:

- `no-tracker-ids-in-comments`: a tracker ID; why:
  [docs/decisions/tracker-ids-in-comments.md](docs/decisions/tracker-ids-in-comments.md).
  `no-tracker-ids-in-docstrings` (from v0.7.0) is its Python docstring partner, a regex too: it fails a tracker ID on
  the line that opens a triple-quoted string in a `.py` file; same decision record.
- `no-criterion-labels-in-comments`, `no-do-not-remove-comments`, `no-dated-decisions-in-comments` and
  `no-todo-comments`: a "Criterion N" label, a "do not remove" label, a date beside a decision word, or a comment
  that starts with TODO or FIXME; why:
  [docs/decisions/comment-lint-hooks.md](docs/decisions/comment-lint-hooks.md).

Two are Python hooks ([comment_lint/echo.py](comment_lint/echo.py), installed by pre-commit through
[pyproject.toml](pyproject.toml)) that fail a comment saying only a name; why, and what they leave to the reviewer:
the same decision record.

- `no-name-echo-comments`: a whole-line comment whose words are the name on the next code line.
- `no-name-echo-docstrings`: a function or class in a `.py` file whose single-line docstring says only its name.

Six more Python hooks ([comment_lint/patterns.py](comment_lint/patterns.py)) find comments with each file type's own
markers and fail a pattern the reviewer kept finding by hand; the decision record has what each matches and its
limits, and a rule map from every Delete rule in the policy to the hooks and the judgement that check it:

- `no-section-banner-comments`: a whole-line comment that is a decoration rule, alone or around a few words.
- `no-broken-punctuation-in-comments`: an empty or unclosed bracket, or `, )`, left by stripping an ID.
- `no-doubled-full-stops`: two full stops after a word, in a code comment or in Markdown text.
- `no-until-workaround-comments`: a note that waits for other work, such as "for now" or "remove this once".
- `no-history-comments`: a story of what the code used to do or the bug behind a change.
- `no-literal-newline-in-markdown`: a literal backslash-n in Markdown text where a line break was meant.

One Python hook ([comment_lint/added.py](comment_lint/added.py), from v0.9.0) reads only what the change adds:

- `no-internal-doc-comments`: a docstring or doc comment on a function, class or type in internal code.

Another repo uses them from its `.pre-commit-config.yaml`, pinned to a tag of this repo. [CHANGELOG.md](CHANGELOG.md)
lists the hooks each tag adds:

```yaml
repos:
  - repo: https://github.com/MichaelHeaton/skills
    rev: v0.4.0
    hooks:
      - id: no-tracker-ids-in-comments
      - id: no-criterion-labels-in-comments
      - id: no-do-not-remove-comments
      - id: no-dated-decisions-in-comments
      - id: no-todo-comments
      - id: no-name-echo-comments
      - id: no-name-echo-docstrings
      - id: no-section-banner-comments
      - id: no-broken-punctuation-in-comments
      - id: no-doubled-full-stops
      - id: no-until-workaround-comments
      - id: no-history-comments
      - id: no-literal-newline-in-markdown
```

The doc reference hooks arrive with the next tag, v0.5.0 (`doc-paths-exist`, `doc-make-targets-exist`,
`check-scripts-wired-in`), and so do the Markdown structure hooks (`changelog-date-order`, `markdown-list-structure`,
`runbook-template-headings`; [why](docs/decisions/markdown-structure-hooks.md)).

`ruff-python-lint` (from v0.6.0) runs ruff with the F, I and ARG rules on Python files: unused imports and arguments,
import order. A repo turns it on by adding the id and landing one whole-tree cleanup pull request with it; the steps and
why formatting is left out are in [docs/decisions/python-lint-hook.md](docs/decisions/python-lint-hook.md).

A Renovate bump of `rev` does not add hook ids: a repo adds the new ids in the same change, or later.

Try one here with `pre-commit try-repo . <hook id> --all-files`; `no-internal-doc-comments`
reads only a change, so give it `--from-ref origin/main --to-ref HEAD` instead. Tests:
`python3 -m unittest tests.test_tracker_id_hook tests.test_comment_hooks tests.test_name_echo_hooks
tests.test_pattern_hooks` (the tests that run the real hooks need pre-commit; the lint pipeline installs it and
runs them). `python3 -m unittest tests.test_comment_policy` fails when a Delete rule is missing from the rule map.

The comment policy itself is one file, [skills/comment-check/policy.md](skills/comment-check/policy.md): what stays,
what goes and where it moves. The coder and the PR reviewer (their routine prompts and roles) and the comment-check
skill name it and copy none of it; `python3 -m unittest tests.test_comment_policy` fails if eight words in a row from
it appear in another instruction file. It lives in the comment-check skill's folder so it ships with the skill.

skills runs the same hooks on itself: its own [.pre-commit-config.yaml](.pre-commit-config.yaml) pins its own tag, as
every other repo does, so Renovate bumps it the same way through [renovate.json](renovate.json). That config turns
on only the `pre-commit` manager, which Renovate leaves off by default; other dependency bumps here are out of its
scope until someone asks for them. [.woodpecker/lint.yaml](.woodpecker/lint.yaml) runs
`pre-commit run --all-files` on each pull request, then `no-internal-doc-comments` on the lines the pull request adds,
and reports the commit status `ci/woodpecker/pr/lint` (not a required check). Run both locally with
`pre-commit run --all-files` and `pre-commit run --from-ref origin/main --to-ref HEAD`. Tests: `python3 -m unittest tests.test_self_lint`,
which also applies every comment hook to every tracked file without pre-commit installed, including hooks newer
than the tag the config pins.

## Claude Code Stop hook

[hooks/pre_commit_stop.py](hooks/pre_commit_stop.py) is a Claude Code Stop hook: when an agent is about to finish, it
runs `pre-commit run --files` on the changed, staged and untracked files that still exist, if the repo has a
`.pre-commit-config.yaml`. On a failure it prints the report to stderr and exits 2, so the agent fixes it before it
stops; when `stop_hook_active` is set (the agent is already fixing) it exits 0, so there is one corrective attempt
only. It does nothing outside a git repo, without a config, with no changed files, or when pre-commit is not
installed (it says so). It is fast feedback only; the repo's required CI check is the guarantee.

It checks the repo at the session's working directory, and only files that are not committed yet (staged, unstaged
and untracked): work already committed locally is not checked, so the coder's own pre-commit run below covers that.

Claude Code reads settings once, at startup, from the folder the session starts in and from `~/.claude/settings.json`.
[.claude/settings.json](.claude/settings.json) registers the hook for a session that starts in a skills checkout. A
routine session starts in a parent folder and checks skills out during the run, so this file is not loaded there:
the routine environment's setup script must write the same entry into `~/.claude/settings.json` (Hand step ticket
SKILLS-288). Both use the same command, so a session that loads both runs the hook once (Claude Code drops identical
hook commands). The command finds the script at `$CLAUDE_PROJECT_DIR/hooks/` (a session started in skills) or
`$CLAUDE_PROJECT_DIR/skills/hooks/` (a session started in the folder that holds the skills clone), and does nothing
when neither exists. Copy the `Stop` entry from that file as it is.

For another repo or a user's own settings with skills checked out elsewhere, use
`python3 /path/to/skills/hooks/pre_commit_stop.py` as the command instead.

Registered in user settings, the hook runs in whatever repo the session's working directory is in, with that repo's
`.pre-commit-config.yaml`. A clean checkout runs nothing. So a session that checks out a PR head, as the PR reviewer
does, should write its own files (the review body, comments) outside any checked-out repo, or a PR's own hooks run.

Agents push through Agent Author PR patches, not `git commit`, so a git pre-commit hook never fires for them, and a
repo the coder clones next to skills is outside the hook's working directory. So the coder lints the committed
patch itself with the pre-push gate below before building it ([profiles/routines/coder.md](profiles/routines/coder.md) step 5).
Tests: `python3 -m unittest tests.test_pre_commit_stop_hook`.

## Pre-push gate

[scripts/pre_push_gate.py](scripts/pre_push_gate.py) is the check the coder runs in the target repository's clone
before every Agent Author PR call (a new pull request, a fix push or a merge-main), with `--repo <clone>` and
`--base origin/<base>`. It refuses the push (exit 1) and
prints what to fix when:

- **lint** fails: `pre-commit run --from-ref <base> --to-ref HEAD`, the same files CI lints, whole files, so an old
  hit in a touched file is the pull request's to fix;
- **the description** (`--body`) names a file or test that is not in the diff, an API version that no
  `openapi.yaml` or `service.yaml` the diff changes has at HEAD (spec files of other services are not compared), or
  says `No doc impact:` while docs changed. Fenced code blocks and a `## References` section are not checked, so
  unchanged files can be named there;
- **old wording** survives: a distinctive value the diff removed or replaced (a renamed identifier, path or setting,
  a deleted file's path, a changed quoted string, limit or default) that the head still contains outside the changed
  lines. The gate takes the values from the removed lines with fixed rules and a stoplist, drops any that the
  added lines still carry, and runs one `git grep` at HEAD. It prints each hit as file:line grouped by token. Fix
  the hit, or list the token in the description under `## Old wording kept on purpose` as a bullet naming it with
  a reason of a few words; the section is not checked as a description of the diff. It runs only with `--body`.
  Prose that no longer holds but does not carry the old token stays with the reviewer;
- **the ticket** (`--ticket ticket.json --run-id <session id>`, the coder's fresh `get_ticket` read) lacks
  `status`, `blocked_by`, `waits`, `waiting` or `lease` (there and empty means none; a held `lease` does not refuse), or shows
  a hold, a close, a block or a wait other than Iris's automatic `pr` wait; an owner comment since the claim that no comment
  quotes (a short one in a `>` line); a ticked criterion with no comment since the claim that names
  `Criterion N`, quotes its verify command and has a fenced output block; a follow-up or "later" in the description with no ticket ref; or a change to an
  approved file under `docs/design/` with no `sign-off: approved` line in an owner comment;
- **a review round** (`--review-round`) conflicts with the base (the files are named), or is behind it without
  `--behind-ok` (the flag for a pull request whose `mergeable_state` is `behind`, which the merge train brings up to
  date), or, with `--before <head before the merge> --after
  <merge commit>`, the merge dropped a line the pull request had added (`--accept-dropped <path>` for a deliberate
  one, with the reason in the description).

Its first output line, `pre-push gate: PASS (...)` or `pre-push gate: FAIL (...)`, is the one the coder quotes in
its ticket comment. Exit 2 means bad arguments or no such base. Tests:
`python3 -m unittest scripts.tests.test_pre_push_gate`.
