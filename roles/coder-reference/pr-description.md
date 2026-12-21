# PR description template

The coder writes every pull request description in this layout, top to bottom, and rebuilds the whole of it on every
push. The risk comes first so the reader sees it before the summary or the merge button. The repository's own pull
request template, where it has one, adds its sections after `## Summary`.

```markdown
## Risk: low|medium|high

- **Could break:** <each way this change could break something already running, one per bullet, or `nothing
  running depends on this`>
- **Mitigated by:** <for each break mode, the test that makes it happen and proves it is survived (its name), or the
  pull request that landed first>
- **Person step:** <`none`, or what the owner must do before or after the merge, with the Hand step ticket>
- **Merge:** auto-merge after CI and the reviewer pass | owner's merge, because <reason>

## Summary

<what the change does and why, from the final diff>

<the rest of the repository's layout: tests run, docs, `## References`, `## Old wording kept on purpose`>
```

## The rating

- **low**: every break mode is mitigated under (a) or (b) of the coder role's "Mitigate before you ship", and a
  revert undoes the change.
- **medium**: every break mode is mitigated, but undoing it takes more than a revert (a manual fix, a data step).
- **high**: a break mode is left that no test or earlier pull request can lower, or the change is a one-way door
  (a backup restore, or it cannot be undone). A high-risk change does not go up as one pull request: hand it back to
  the groomer.

`## Risk:` is the first line: nothing above it, not a title, a badge or a blank heading.
