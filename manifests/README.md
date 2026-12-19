# Systems manifest

`systems.json` says which machines each skill installs on. It is the one input a
deploy reads, so a skill reaches a machine because someone put it there, never
because it was in the repo.

## Format

- `systems` names every system a skill can go to. Today that is `personal` (the
  home Mac, and any machine copied from it) and `work` (the employer laptop).
- `skills` maps each skill id to the systems it installs on. One entry, one
  line: drop a system to keep the skill off that machine.

Both lists are checked by `scripts/tests/test_systems_manifest.py`, which also
fails when a `skills/<id>/` folder is missing from the map. A new skill is
therefore a deliberate row, not a silent install on every machine.

A gateway-served skill (one with `roles` in its front matter) has the row `[]`:
the gateway serves it, so no machine gets a local copy
([why](../docs/decisions/gateway-skill-front-matter.md)). Every other skill
names at least one system.

## Changing the split

Edit the skill's line and open a pull request. Nothing else reads the file, and
no harness-specific setting belongs in it: it only answers which systems get the
skill. What a consumer may load is still a profile (`profiles/`).
