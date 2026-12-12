#!/usr/bin/env python3
"""Claude Code Stop hook: run pre-commit on the files the agent changed before it finishes.

Registered as a Stop hook (see .claude/settings.json and the README section "Claude Code Stop hook"). Claude Code
sends a JSON object on stdin with at least `cwd` and `stop_hook_active`. The hook:

- does nothing (exit 0) outside a git repo, in a repo without `.pre-commit-config.yaml` at its top level, when no
  file changed, or when pre-commit is not installed (it says so on stderr; CI stays the guarantee);
- otherwise runs `pre-commit run --files <changed, staged and untracked files that still exist>` at the top level;
- on a failure prints pre-commit's report to stderr and exits 2, which Claude Code hands back to the agent to fix;
- allows one corrective attempt only: when `stop_hook_active` is true (the agent is already continuing because of
  this hook) it exits 0 without running, so a check the agent cannot fix never loops.

Usage: python3 hooks/pre_commit_stop.py < hook-input.json
Tests: python3 -m unittest tests.test_pre_commit_stop_hook -v
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG = ".pre-commit-config.yaml"
BLOCK = 2


def git(top, *args):
    out = subprocess.run(["git", "-C", str(top), *args], capture_output=True, check=True)
    return [p for p in out.stdout.decode("utf-8", "surrogateescape").split("\0") if p]


def toplevel(cwd):
    out = subprocess.run(["git", "-C", str(cwd), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(out.stdout.strip()) if out.returncode == 0 else None


def changed_files(top):
    """Staged, unstaged and untracked files that still exist, relative to the top level, in a stable order."""
    names = set(git(top, "diff", "--cached", "--name-only", "--diff-filter=d", "-z"))
    names |= set(git(top, "diff", "--name-only", "--diff-filter=d", "-z"))
    names |= set(git(top, "ls-files", "--others", "--exclude-standard", "-z"))
    return sorted(n for n in names if (top / n).is_file())


def pre_commit_command():
    exe = shutil.which("pre-commit")
    if exe:
        return [exe]
    probe = subprocess.run([sys.executable, "-c", "import pre_commit"], capture_output=True)
    return [sys.executable, "-m", "pre_commit"] if probe.returncode == 0 else None


def main(stdin=sys.stdin):
    try:
        event = json.load(stdin)
    except ValueError:
        event = {}
    if event.get("stop_hook_active"):
        return 0
    top = toplevel(event.get("cwd") or os.getcwd())
    if top is None or not (top / CONFIG).is_file():
        return 0
    files = changed_files(top)
    if not files:
        return 0
    command = pre_commit_command()
    if command is None:
        print(f"pre-commit Stop hook: {top} has {CONFIG}, but pre-commit is not installed; not checked.",
              file=sys.stderr)
        return 0
    run = subprocess.run([*command, "run", "--files", *files], cwd=top, capture_output=True, text=True)
    if run.returncode == 0:
        return 0
    print(
        f"pre-commit failed on the changed files in {top}. Fix what it reports (a hook may already have rewritten "
        f"a file), then rerun `pre-commit run --files <changed files>`.\n",
        file=sys.stderr,
    )
    sys.stderr.write(run.stdout + run.stderr)
    return BLOCK


if __name__ == "__main__":
    sys.exit(main())
