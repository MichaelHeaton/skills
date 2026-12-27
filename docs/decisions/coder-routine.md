# Why the coder routine prompt says what it says

The reasons behind rules in [the coder routine](../../profiles/routines/coder.md) and the files it points to in
`roles/coder-reference/`. Read the matching entry before you change or remove one of those rules. "Step" means a step
of the prompt. The other files are [open-pull-request.md](../../roles/coder-reference/open-pull-request.md) and
[merge-main.md](../../roles/coder-reference/merge-main.md).

## How the prompt is laid out

A run reads the whole prompt, so it holds only what every run needs. A case that most runs never meet is in a file
under `roles/coder-reference/`, and the prompt says when to read it.

The role file, [roles/coder.md](../../roles/coder.md), is for a run the headless runner starts. It was a second long copy
of these steps, and the two drifted: the prompt learned merge-main mode and the role did not. It now names the prompt
and lists only what differs.

## The rules

### The `groomed or in progress` gate (step 2)

A backlog ticket has not been groomed, so its criteria, repository and needs-a-person steps are not settled yet, and
the groomer exists to settle them first. The gate already lets in an in-progress ticket, so it does not refuse a
resumed ticket. The stale "approve-only-groomed" refusal is in Iris, not in this prompt: agent approval refuses a
ticket that is already in progress, so the dispatcher never offers it. That fix is made in Iris.

### Merge-main mode (merge-main.md)

A PR that fell behind `main` or conflicts with it could not be fixed in patch mode alone, and a run that found nothing
it could do ended with no claim and no comment (nexus#205, 2 Dec 2026). Agent Author PR's merge-main mode makes a real
two-parent merge commit, so the coder merges main in first when the PR needs it and fixes the findings on the new
head; and no run past the kill switch ends without a ticket comment.

### A PR that is only `behind` is left alone (open-pull-request.md, merge-main.md)

On 23 Dec 2026, 28 of 65 pushes to nexus PRs only merged main in, each push ran all of CI, and 6 PRs merged. The next
merge made the others stale again. GitHub reports `behind` only where the base requires up-to-date branches, and there
the merge train (homelab-infra docs/runbooks/pr-review-sweep.md, rule 17) updates the one PR that merges next, so
nothing merges untested against main. An approved `behind` PR in a stacked-PR stack is the coder's: stacked PRs cannot
use auto-merge, so the train skips them, and GitHub refuses update-branch on them (homelab-infra
docs/runbooks/agent-author-pr.md, section Stack overlapping PRs).

### A nit-only approval is not work (open-pull-request.md)

A push that only fixes Nits drops the approval on GitHub and starts CI again. On 27 Dec 2026 such pushes followed fresh
approvals on nexus#524 and nexus#526. Michael decided that day (LAB-3715) that an approved PR with only Nits lands as
approved and the Nits go on its ticket, which replaces the same-PR part of SKILLS-385 decision 3. A push made for
another reason restarts CI anyway, so it carries the Nit fixes. The rule is stated in the prompt too, so a run started
by hand does not push.

### `behind_by` and the required contexts are read (open-pull-request.md)

On 9 Dec 2026 the coder stopped with "nothing to do" on homelab-infra#3603 (skills 26cfde8) while the PR was 5 commits
behind `main` and its one required status, `ci/woodpecker/pr/static-checks`, had never posted at the head (Woodpecker
missed the webhook). Branch protection there is not strict, so `mergeable_state` never says `behind`, no merge train
runs, and a required context that never posted fails no check, so it only shows as `blocked`. Michael's rule is that
nothing merges green against a stale `main`. So staleness comes from compare `behind_by`, the required contexts are
read from branch protection and rulesets and matched against the head, and the "nothing to do" comment states both so
a wrong one is easy to spot. The ci_run_status tool merge-main.md uses is served by the "Iris (coder agent)"
connector: its server instructions list ci_run_status and ci_error_log, and ci_start_request on the coder profile only
(seen by the coder run of 10 Dec 2026, session_013LWo5LpuxZL3kmjmFqGLxP). A connector can change, so merge-main.md
says what to do when the tool is missing or errors.

### The pre-push gate, scripts/pre_push_gate.py (step 5)

In the review retro of 11 to 13 Dec 2026, 71 of about 300 Nits were ones a check run before the push would have
caught, about 60 were a PR description or doc that no longer matched the head after a fix push or a main merge, and
only 31 of 177 merged PRs passed their first review. The gate lints with CI's own `--from-ref` command rather than a
hand-picked `--files` list, so an old hit in a touched file fails here and not in CI, and it checks the description
against the diff deterministically. The earlier `pre-commit run --files` step existed because a patch fires no git
hook and the skills Stop hook (hooks/pre_commit_stop.py) checks only uncommitted files; the gate keeps that reason and
widens the file set to CI's.

### Agent Author PR is started with ci_start_request (step 5)

On 19 Dec 2026 the GitHub workflow agent-author-pr.yml was disabled with the other agent jobs on the runner LXC, which
is being retired. The Woodpecker pipeline `agent-author-pr` runs the same script on its own credentials agent, and n8n
starts it for the coder only. ci_start_request carries each value in the call, so there is no file to attach: the
patch is the printed patch.b64 copied exactly. The job checks every file's result against the patch's blob ids and
refuses any slip with nothing committed (a diff rebuilt from memory was refused that way the same day), and the `Tree
check passed` line lets the coder compare the pushed tree with its own.

### A ticket closed to the agent (before step 1)

On 11 Dec 2026 every coder run on a cp-verdant pull request got `Kong 404: Tenant not found` for its ticket and
stopped without writing anything, so nothing said why (LAB-2589). The ticket and its comments are out of reach, so
the run's last message and its failed result carry the reason. Michael decided on 27 Dec 2026 (SKILLS-567) that the
run posts no pull request comment: the starter posts it (LAB-3791). The reviewer prompt has the same rule. One retry
covers a short outage, and a 502 or 503 is named apart so it is not read as a missing grant.
