"""skills runs its own shared hooks: .pre-commit-config.yaml and the Woodpecker pipeline .woodpecker/lint.yaml.

Run: python3 -m unittest tests.test_self_lint -v
"""
import re
import subprocess
import unittest
from pathlib import Path

from tests.test_tracker_id_hook import HOOK_ID, hook

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".pre-commit-config.yaml"
PIPELINE = ROOT / ".woodpecker" / "lint.yaml"


class Config(unittest.TestCase):
    def setUp(self):
        self.text = CONFIG.read_text(encoding="utf-8")

    def test_pins_this_repo_at_a_release_tag(self):
        self.assertIn("- repo: https://github.com/MichaelHeaton/skills\n", self.text)
        self.assertRegex(self.text, r"\n    rev: v\d+\.\d+\.\d+\n")

    def test_runs_the_hook_this_repo_defines(self):
        self.assertIn(f"- id: {HOOK_ID}\n", self.text)
        self.assertEqual(hook()["id"], HOOK_ID)


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.text = PIPELINE.read_text(encoding="utf-8")

    def test_runs_on_pull_requests_to_main(self):
        self.assertIn("  - event: pull_request\n    branch: main\n", self.text)

    def test_trusts_the_workspace_before_running_every_file(self):
        trust = self.text.index('git config --global --add safe.directory "$PWD"')
        run = self.text.index("pre_commit run --all-files")
        self.assertLess(trust, run)

    def test_pins_the_pre_commit_version_in_a_writable_venv(self):
        # The image's /opt/venv is root-owned and the step is not root, so a plain `python3 -m pip install` fails.
        self.assertIn("python3 -m venv /tmp/pre-commit-venv\n", self.text)
        self.assertRegex(self.text, r"/tmp/pre-commit-venv/bin/pip install [^\n]*pre-commit==\d+\.\d+\.\d+\n")
        self.assertNotIn("python3 -m pip install", self.text)


class RepoIsClean(unittest.TestCase):
    """The hook's regex over every tracked file it would check, as pre-commit's pygrep does, so no install is needed."""

    def test_no_tracked_file_has_a_tracker_id_in_a_comment(self):
        h = hook()
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True,
                               check=True).stdout.split("\0")
        hits = []
        for name in files:
            if not name or not re.search(h["files"], name) or re.search(h["exclude"], name):
                continue
            path = ROOT / name
            if not path.is_file():
                continue
            for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if re.search(h["entry"], line):
                    hits.append(f"{name}:{n}")
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
