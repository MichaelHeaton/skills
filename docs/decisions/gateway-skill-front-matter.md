# Front matter for gateway-served skills

## Decision

The gateway's skill tools serve every skill under `skills/` to anyone allowed to call them, filtered by the skill's
`roles`. A skill meant for more than the admins is a **gateway-served skill**, and it follows four rules.

1. **`roles`** lists the identity-provider group names allowed to see the skill, on one line:
   `roles: [group-a, group-b]`. A skill with no `roles`, or an empty list, is for the admin group only. A value
   that is not a list of group names hides the skill from everyone, so write it in the one-line form.
2. **`version`** is a whole number, `1` for a new skill and one higher on every change to anything in the skill's
   folder, in the same pull request. Only a skill with `roles` carries it.
3. **Migrate and remove.** When a skill starts being served by the gateway, remove every other copy of it: claude.ai
   account uploads and local skill folders. Its row in [manifests/systems.json](../../manifests/systems.json) is
   `[]`, so no deploy from this repo installs it on a machine, and it is left out of the `skills` list in
   [.claude-plugin/marketplace.json](../../.claude-plugin/marketplace.json), so the Claude plugin does not serve it.
4. **Scoping follows tools.** A skill may tell the agent to use only tools that every group in its `roles` may call
   on the gateway path that serves it. Check the skill's tool names against that path's allow list before adding a
   group to `roles` or a tool to the skill.

Gateway-served skills are named `iris-<name>`. A skill named `iris-` before this decision, with no `roles`, is not
gateway-served and keeps its old front matter.

Skills that are not gateway-served keep the Agent Skills fields `name` and `description` only, and their version
is still the repo commit they were read from.

## Why

- **`roles`**: the gateway's skill tools read it to decide who sees a skill, so that the family's assistant lists
  only skills meant for it. Admin-only by default means a skill is never shown more widely than someone chose.
- **`version`**: the gateway serves `main` through a cache, and a caller sees the text, not a commit. A number in
  the text lets the caller, and the usage logs, say which version was used. The repo's own versioning rule (commit
  SHA as the version) was chosen to avoid hand bumping; it still holds for every other skill, because they are
  read from a checkout whose commit is known.
- **Migrate and remove**: two copies of one skill drift. Once the gateway serves a skill, the gateway copy is the
  one to keep.
- **Scoping follows tools**: a skill that names a tool a reader's group cannot call fails for that reader halfway
  through, after it has already done part of the work.

## What enforces it

`scripts/tests/test_gateway_skills.py` fails a skill with `roles` that is not named `iris-...`, whose `roles` is
not a one-line list of group names, that has no whole-number `version`, whose manifest row is not `[]`, or that is
listed in the plugin's `skills`; and a `version` without `roles`. A skill's own test checks its tools against its roles' allow list, as
`scripts/tests/test_skill_iris_basics.py` does. That the version went up in a change is left to the reviewer.
