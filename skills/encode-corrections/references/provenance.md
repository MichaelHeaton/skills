# Provenance

The ideas come from two pstack skills, `correct` and `principle-encode-lessons-in-structure` (https://github.com/cursor/plugins, `pstack/skills`, MIT, Copyright (c) 2026 Lauren Tan), at commit `4d5593ed7f5d978ab643800443aad3d8c131d289`. The licence is in `../LICENSE`.

This skill is written in our own words. From `correct`: fix a repeated mistake at the highest level that works (design, types, a check whose error names the fix, a test, docs last), prove the check on a real past mistake, run the same command locally and in CI, fail only on new copies, and keep a table pairing each rule with its enforcer. From `principle-encode-lessons-in-structure`: a repeated instruction becomes structure, not more text. Our own additions: a code comment that applies beyond its line is a rule in the wrong place (DRY), and the owner approves each new check through the PR review and merge.
