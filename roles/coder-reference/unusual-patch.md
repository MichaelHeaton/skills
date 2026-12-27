# Sending an unusual patch

Read this when `patch.b64` is over 65536 characters, when Agent Author PR refused the patch, or when the change adds an
executable file, changes a file's mode or deletes an executable file.

- **Too long for one value.** Cut it into pieces with `python3 scripts/make_agent_patch.py <base> --pieces` in
  homelab-infra, and send them in the same call as `INPUT_PATCH`, then `INPUT_PATCH_2` to `INPUT_PATCH_7` in order. At
  most 400000 characters in all, and 440000 with title, body and replies. The job joins them into one commit.
- **Refused for a slip in the copy.** Nothing was committed. Make the patch again and send the new output.
- **Plain text.** The plain unified diff, the same `git diff --full-index <base> HEAD` text starting with `diff --git`
  (or `python3 scripts/make_agent_patch.py <base> --plain` in homelab-infra), is also accepted. The ci API replaces
  `${CI_...}` names in plain values, so gzip and base64 stay the default and are required when the diff contains one.
- **Executable files.** The job refuses a new executable file, a mode change and deleting an executable file. A
  content-only edit to an existing executable file is allowed. That push is a Hand step ticket (step 6 of the coder
  routine's prompt) with the patch attached.
