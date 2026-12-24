"""Runs the hooks of this working tree, uncommitted changes included, with the real pre-commit on a scratch repo.
"""
import atexit
import json
import os
import re
import shutil
import subprocess
import tempfile
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".pre-commit-hooks.yaml"
INSTALL_TIMEOUT = 300


def init_repo(path):
    path.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)


def copy_hook_repo(dest):
    for src in (HOOKS, ROOT / "pyproject.toml", *sorted((ROOT / "comment_lint").glob("*.py"))):
        target = dest / src.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, target)


@cache
def shared_folder():
    # A cache kept between runs could serve an older copy of the hooks.
    tmp = tempfile.TemporaryDirectory()
    atexit.register(tmp.cleanup)
    folder = Path(tmp.name)
    hooks_repo = folder / "hooks"
    init_repo(hooks_repo)
    copy_hook_repo(hooks_repo)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
    subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
    rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=hooks_repo, check=True, capture_output=True,
                         text=True).stdout.strip()
    ids = re.findall(r"(?m)^- id: (\S+)$", (hooks_repo / HOOKS.name).read_text(encoding="utf-8"))
    config = {"repos": [{"repo": str(hooks_repo), "rev": rev, "hooks": [{"id": i} for i in ids]}]}
    (folder / "config.yaml").write_text(json.dumps(config), encoding="utf-8")
    return folder


def pre_commit(work, *args):
    return subprocess.run(["pre-commit", *args], cwd=work, capture_output=True, text=True, timeout=INSTALL_TIMEOUT,
                          env={**os.environ, "PRE_COMMIT_HOME": str(shared_folder() / "cache")})


def run_hooks(work, *args):
    return pre_commit(work, "run", "--config", str(shared_folder() / "config.yaml"), *args)


def try_repo(work, *args):
    # `pre-commit try-repo` builds its own cache on every call, whatever PRE_COMMIT_HOME says.
    return pre_commit(work, "try-repo", str(shared_folder() / "hooks"), *args)
