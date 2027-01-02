# Checking and fixing an open pull request

Read this when the payload is a pull request, or when the ticket you resume already has an open one. "Step" means a step
of the coder routine's prompt.

Below, the reviewer is `michaelheaton-pr-reviewer[bot]`, and its latest review counts only when it is at the current
head.

## Whose pull request it is

It is yours to change only when it is open and opened by `MichaelHeaton` or `michaelheaton-coding-agents[bot]`. If
someone else opened it, comment once on its ticket, if it names one, with
`not opened by Michael or the coding-agents App`, and stop.

## Read its state

```bash
gh api repos/<owner>/<repo>/pulls/<n> --jq '.head.sha, .head.ref, .base.ref, .mergeable, .mergeable_state'
gh api repos/<owner>/<repo>/compare/<base>...<head sha> --jq .behind_by
gh api --paginate repos/<owner>/<repo>/pulls/<n>/reviews --jq '.[] | select(.user.login=="michaelheaton-pr-reviewer[bot]") | (([(.body // "") | scan("<!-- pr-reviewed-commit: ([0-9a-f]{40}) -->")] | last | .[0]?) // .commit_id)[:12] + " " + (.body | [scan("(?m)^Verdict: [a-z ]+")] | last // "no verdict")'
gh api --paginate repos/<owner>/<repo>/pulls/<n>/commits --jq '.[] | .sha[:12] + " " + (.parents | length | tostring)'
gh api repos/<owner>/<repo>/commits/<sha>/check-runs
gh api repos/<owner>/<repo>/commits/<sha>/status
gh api repos/<owner>/<repo>/branches/<base> --jq '.protection.required_status_checks.contexts[]'
gh api repos/<owner>/<repo>/rules/branches/<base> --jq '.[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context'
gh api 'repos/<owner>/<repo>/stacks?per_page=100' --jq '[(if type=="array" then . else .stacks end)[] | .pull_requests[] | (.number? // .)] | index(<n>) != null'
```

- A null `mergeable` or an `unknown` state means GitHub is still computing it: read again after 10 seconds.
- `behind_by` is what says a branch is out of date. A base whose protection is not strict never shows `behind`.
- The reviews command prints one line per review, oldest first: the head it read and its verdict.
- The commits command prints one line per commit, oldest first: the commit and its number of parents. Two is a merge.
- The required contexts are both lists together: branch protection and rulesets.
- The last command prints `true` when the pull request is in a stack. A 404 means there are no stacks.
- Its ticket is the one its title or body names.

## Is there work

There is work when at least one of these holds. Read every one before you say there is none.

- **Changes needed.** The latest review says `Verdict: changes needed`.
- **A failing check** at the head, a check run or a commit status.
- **A required context with neither a commit status nor a check run at the head.** It is work, not a pass: a `blocked`
  pull request with every check green is usually this. A pending one is still running and is not work. `agent-review` is
  the reviewer's own status, so a missing or pending one is the reviewer's work, not yours.
- **Main has to come in:** `mergeable_state` is `dirty`, or `behind_by` is above 0 while the state is not `behind`.
- **`behind`, approved and in a stack.** The merge train skips a stacked pull request, and GitHub refuses update-branch
  on it. Approved means the latest review says `Verdict: ready to merge`.

A pull request that is only `behind` is the merge train's, not work for you.

An approved pull request with only Nits open is not work: push nothing and stop. PR Review Sweep writes the Nits on the
ticket. A case in the list above is still work on such a pull request. A Nit is a `🟡 Nit` row under `Verdict: ready to
merge`. The reviewer marks anything that must be fixed before the merge as Important. When you push for another reason
(a changes-needed review, a failed check or a conflict), fix the open Nits in that same push. A merge of main for any
other cause carries no Nit fix.

If none holds and the pull request is the payload, comment once on the ticket and stop. A resumed ticket is different:
its pull request having no work does not end the run. Do whatever steps 4 to 7 still leave open (the move to pr_open, a
Hand step ticket, the evidence comment), then end the lease. The comment:

```text
coder: nothing to do on <repo>#<n>: <mergeable_state>, behind_by <N>, required <context>=<state at head> for each required context, <latest verdict>, <checks>
```

## Before you fix anything

When the latest review says `Verdict: changes needed`, count the fixes already pushed, not the reviews: a round is a
commit with one parent whose last review before it says `changes needed`. A merge of main is not a fix, and two reviews
at one head are one round. Commits pushed after the same review are one round too. A push after an approval does not
count. At three, push no more fixes: stop under the stopping rule and ask Michael how to go on, with what keeps coming
back.

Check out the head branch: `agent/<slug>` on an agent pull request, its own branch name on one Michael opened.

Read [merge-main.md](merge-main.md) when the pull request is `dirty`, has `behind_by` above 0, or has a required context
that never posted. It says whether main comes in first.

## Fixing findings

Once there is work, address every open finding, Nits included: the goal is clean, easy-to-support code. Answer
`Not changed: <reason>` only when a finding is wrong or truly out of the ticket's scope, and say so on the ticket.
Change nothing else.

**Each fix comes with a check** ([why](../../docs/decisions/review-findings-need-checks.md)): a test or other check that
names the finding. Run it on the old code, where it must fail, then on the fix, and keep both outputs.

- When no check fits (judgement, design, wording), say why on the thread and count the finding as `judgement`. A finding
  whose Source in the review is not `judgement` is `checkable`: say why it still cannot be checked.
- Fix the cause. Never weaken, skip or disable a test or check to clear a finding. One that is itself wrong is fixed in
  its own change, with the reason on the ticket.
- A finding left for later goes to a linked ticket, named on its thread.

If Agent Author PR refuses a push because it only answers Nits or would drop the approval, or the pull request merged,
stop and do not send it again.

**Replies.** Every unresolved review thread gets one entry in `replies.json`, sent as `INPUT_REPLIES`. The comment id is
that of the thread's first comment, from `gh api repos/<owner>/<repo>/pulls/<n>/comments`:

```json
[{"comment_id": 1, "body": "Fixed in this push: <what changed, and the test that now covers it>"}]
```

A finding you did not change gets `"Not changed: <reason>"` as its body. Never resolve a thread; the reviewer does that
after it checks your fix.

**A failing check.** Read its log before you fix it. When the status links to woodpecker.specterrealm.com, call the
connector's `woodpecker_step_log` with `repo` the repository name, `pipeline` the number at the end of the status link,
and `step` the failing step (leave it out to get every step). A GitHub Actions check keeps
`gh run view <run id> --repo <owner>/<repo> --log-failed`. Quote the failing lines in the fix and in the step 6 comment;
never ask Michael for the log.

## Sending the fix

- Diff only your new commits against the current head, and reuse the slug (branch `claude/<slug>` for `agent/<slug>`):
  `git diff --full-index <PR head sha> HEAD | gzip -9 | base64 -w0 > patch.b64`.
- When Michael opened it, use `INPUT_BRANCH=claude/<slug>` (any new slug) and
  `INPUT_TARGET_BRANCH=<the PR's head branch>`. The job adds one Verified commit by the App to that branch, leaves the
  title and body alone, and starts the reviewer on the new head. It refuses a pull request opened by anyone else.
- Send the full description of the whole pull request as `INPUT_BODY`, not a summary of this push.

## In the step 6 comment

Add its `behind_by`, each required context with its state at head, and any merge-main run with the `mergeable_state`
after it.

When you fixed findings, name the new tests and end with this line:

```text
Findings fixed: N. Tests or checks added: N. Left as judgement: N. Deferred to a ticket: N.
```
