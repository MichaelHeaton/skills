# Bringing main into an open pull request

Read this when an open pull request is `dirty`, has `behind_by` above 0, or has a required status context that never
posted at the head. How to read those: [open-pull-request.md](open-pull-request.md). "Step" means a step of the coder
routine's prompt.

## Does main come in

- **`mergeable_state` is `behind`:** no. Make the fixes on the pull request's own head; the merge train brings main in
  when it is next to merge. Three exceptions, where main does come in:
  - it is approved and in a stack;
  - a required context never posted at the head, and the push restarts CI;
  - a required check fails at the head for a cause main has already fixed (name the commit on main in the step 6
    comment).
- **`dirty`:** yes.
- **`behind_by` above 0 with any other state:** yes.

Main comes in before any fix, through Agent Author PR's merge-main mode, never as main's files in a normal patch: a
one-parent catch-up commit leaves the pull request dirty.

## Start it

First read the pipeline's inputs on homelab-infra main:

```bash
gh api repos/MichaelHeaton/homelab-infra/contents/docs/runbooks/agent-author-pr.md -H 'Accept: application/vnd.github.raw'
```

The sections are Woodpecker pipeline and Merge main into an open PR. If `INPUT_MERGE_MAIN` or `INPUT_TARGET_BRANCH` is
gone or means something else, stop under the stopping rule and quote it.

Then make the step 5 `ci_start_request` call with these variables and no `INPUT_REPLIES`:

- `INPUT_REPO=<repo>`
- `INPUT_BRANCH=claude/<slug>` (required, but unused here)
- `INPUT_TITLE=chore: merge main into <head branch> (<REF>)` (the merge commit's headline)
- `INPUT_BODY=Merge main into <head branch> (<REF>).` (not used)
- `INPUT_TICKET=<REF>`
- `INPUT_TARGET_BRANCH=<head branch>`
- `INPUT_MERGE_MAIN=<head sha>`
- `INPUT_PATCH`, only when it conflicts (next section)

With `mergeable` true there is no conflict, so send no patch: the job has GitHub make the merge commit (update-branch).
For a pull request in a stack the job builds that commit itself, and when a path changed on both sides it needs the
patch: then follow the next section.

## When it conflicts

With `mergeable` false:

1. `git fetch origin main <head branch>`, `git checkout -B merge-main origin/<head branch>`, `git merge origin/main`.
2. Resolve every conflict keeping both sides' intent; no conflict marker may remain. Then `git add` the resolved files
   and `git commit --no-edit`. If a conflict needs a choice between the two sides that the ticket does not settle, stop
   under the stopping rule naming the paths and the choice.
3. Run the tests, self-review the resolution as in step 5, and run the pre-push gate with
   `--review-round --before HEAD^1 --after HEAD` and no `--body` until it passes.
4. Build the patch from only the paths both sides changed:

```bash
HEAD_SHA=$(git rev-parse HEAD^1); MB=$(git merge-base HEAD^1 HEAD^2); PR=(); BOTH=()
while IFS= read -r -d '' p; do PR+=("$p"); done < <(git diff -z --name-only "$MB" HEAD^1)
while IFS= read -r -d '' p; do
  for q in "${PR[@]}"; do [ "$p" != "$q" ] || BOTH+=("$p"); done
done < <(git diff -z --name-only "$MB" HEAD^2)
[ "${#BOTH[@]}" -gt 0 ] || { echo 'no path changed on both sides' >&2; exit 1; }
git diff --full-index "$HEAD_SHA" HEAD -- "${BOTH[@]}" | gzip -9 | base64 -w0 > patch.b64
```

The paths are NUL-separated and quoted, so a space does not split one, and an empty list would diff every path.

If it prints `no path changed on both sides` (for example a rename on one side and an edit on the other), send nothing:
stop under the stopping rule naming the paths `git merge` reported as conflicted. A path resolved to exactly the pull
request's own version has no diff line and is refused as missing: resolve it to main's version plus the pull request's
change.

## After it

1. Wait for the run as in step 5. Read the pull request again and keep its `mergeable_state` and `behind_by` for the
   step 6 comment.
2. Fetch the new head and run the pre-push gate on it with
   `--review-round --before <old head sha> --after <new head sha>` and no `--body`. If it says the merge dropped the
   pull request's own edits, restore them in the fix patch.
3. Make the review fixes on top of the new head. The fix patch is diffed against that new head sha.

## A required context that never posted

The merge-main push is a new head, so CI runs again: read the required contexts at the new head once a minute for up to
10 minutes, and stop reading as soon as each has a status.

If one is still missing after that, or the pull request was not behind, check the repository's CI with `ci_run_status`
(`repo` is the repository name). If `ci_run_status` is not on the connector or returns an error, do not retry it: go
straight to the Hand step ticket and say in it that `ci_run_status` was unavailable, with the error.

You cannot make CI post a status (no empty commit, no re-push of the same head). If nothing you push will start it, it
is a Hand step ticket (step 6): start or redeliver that context's pipeline for the head, naming the context, the head
sha and what you read.
