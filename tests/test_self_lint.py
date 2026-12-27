"""skills runs its own shared hooks (.pre-commit-config.yaml, .woodpecker/lint.yaml) and renovate.json bumps their pin.

Run: python3 -m unittest tests.test_self_lint -v
"""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from comment_lint.echo import echo_comments, echo_docstrings
from comment_lint.patterns import CHECKS, read_lines
from tests.test_comment_hooks import ALL
from tests.test_comment_policy import DOC_REFERENCE_HOOKS, MARKDOWN_STRUCTURE_HOOKS, PYTHON_LINT_HOOKS
from tests.test_name_echo_hooks import COMMENTS, DOCSTRINGS
from tests.test_pattern_hooks import reads
from tests.test_tracker_id_hook import DOCSTRING_HOOK_ID, HOOK_ID, HOOKS, hook

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".pre-commit-config.yaml"
PIPELINE = ROOT / ".woodpecker" / "lint.yaml"
RENOVATE = ROOT / "renovate.json"
ADDED_LINE_HOOKS = ("no-internal-doc-comments",)


class Config(unittest.TestCase):
    def setUp(self):
        self.text = CONFIG.read_text(encoding="utf-8")

    def test_pins_this_repo_at_a_release_tag(self):
        self.assertIn("- repo: https://github.com/MichaelHeaton/skills\n", self.text)
        self.assertRegex(self.text, r"\n    rev: v\d+\.\d+\.\d+\n")

    def test_every_hook_this_repo_defines_is_on_or_named_as_left_out(self):
        defined = re.findall(r"(?m)^- id: (\S+)$", HOOKS.read_text(encoding="utf-8"))
        on = re.findall(r"(?m)^ +- id: (\S+)$", self.text)
        left_out = re.findall(r"(?m)^ +# (\S+) is left out: ", self.text)
        self.assertEqual(sorted(set(on) - {"ruff"} | set(left_out)), sorted(defined))
        self.assertEqual(set(on) & set(left_out), set())


class Renovate(unittest.TestCase):
    def test_bumps_the_pre_commit_pin(self):
        config = json.loads(RENOVATE.read_text(encoding="utf-8"))
        self.assertIs(config["pre-commit"]["enabled"], True)
        self.assertIn("pre-commit", config.get("enabledManagers", ["pre-commit"]))


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.text = PIPELINE.read_text(encoding="utf-8")

    def test_runs_on_pull_requests_to_main(self):
        self.assertIn("  - event: pull_request\n    branch: main\n", self.text)

    def test_trusts_the_workspace_before_running_every_file(self):
        trust = self.text.index('git config --global --add safe.directory "$PWD"')
        run = self.text.index("pre_commit run --all-files")
        self.assertLess(trust, run)

    def test_runs_the_try_repo_hook_tests_with_pre_commit_on_the_path(self):
        run = self.text.index("pre_commit run --all-files")
        tests = self.text.index('PATH="/tmp/pre-commit-venv/bin:$PATH" python3 -m unittest ')
        self.assertLess(run, tests)
        line = self.text[tests:self.text.index("\n", tests)]
        for module in ("tests.test_tracker_id_hook", "tests.test_comment_hooks", "tests.test_name_echo_hooks",
                       "tests.test_pattern_hooks", "tests.test_added_docs_hook"):
            with self.subTest(module=module):
                self.assertIn(f" {module}", line)

    def added_line_step(self):
        block = re.search(r"      - \|\n((?:        .*\n)+)", self.text).group(1)
        self.assertIn(ADDED_LINE_HOOKS[0], block)
        return re.sub(r"(?m)^        ", "", block).replace("/tmp/pre-commit-venv/bin/python -m pre_commit", "echo ran")

    def run_added_line_step(self, event, with_main=True):
        with tempfile.TemporaryDirectory() as tmp:
            git = ["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            if with_main:
                subprocess.run([*git, "update-ref", "refs/remotes/origin/main", "HEAD"], check=True)
            return subprocess.run(["sh", "-e", "-c", self.added_line_step()], cwd=tmp, capture_output=True, text=True,
                                  env={"PATH": os.environ["PATH"], "CI_PIPELINE_EVENT": event})

    def test_the_added_line_hook_gets_both_ends_of_the_change(self):
        done = self.run_added_line_step("pull_request")
        self.assertEqual(done.stdout, f"ran run {ADDED_LINE_HOOKS[0]} --from-ref origin/main --to-ref HEAD\n")
        self.assertEqual(done.returncode, 0)

    def test_a_clone_without_main_fails_and_says_why(self):
        done = self.run_added_line_step("pull_request", with_main=False)
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("No common commit with origin/main", done.stderr)
        self.assertIn("      fetch-target-branch: true\n", self.text)
        self.assertNotIn("depth:", self.text)

    def test_a_manual_run_has_no_change_to_read(self):
        done = self.run_added_line_step("manual", with_main=False)
        self.assertEqual((done.returncode, done.stdout), (0, ""))

    def test_pins_the_pre_commit_version_in_a_writable_venv(self):
        self.assertIn("python3 -m venv /tmp/pre-commit-venv\n", self.text)
        self.assertRegex(self.text, r"/tmp/pre-commit-venv/bin/pip install [^\n]*pre-commit==\d+\.\d+\.\d+\n")
        self.assertNotIn("python3 -m pip install", self.text)


class RepoIsClean(unittest.TestCase):
    """Each comment hook over every tracked file it would check, without pre-commit: the regex hooks as pygrep applies
    them (on bytes), the Python hooks by calling their checks. It covers the hooks newer than the release tag
    .pre-commit-config.yaml pins, too."""

    def test_every_hook_in_the_hook_file_is_checked_here(self):
        ids = re.findall(r"(?m)^- id: (\S+)$", HOOKS.read_text(encoding="utf-8"))
        elsewhere = DOC_REFERENCE_HOOKS + MARKDOWN_STRUCTURE_HOOKS + PYTHON_LINT_HOOKS + ADDED_LINE_HOOKS
        ids = [i for i in ids if i not in elsewhere]
        self.assertEqual(sorted(ids), sorted([HOOK_ID, DOCSTRING_HOOK_ID, *ALL, COMMENTS, DOCSTRINGS, *CHECKS]))

    def test_no_tracked_file_fails_a_comment_hook(self):
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True,
                               check=True).stdout.split("\0")
        hits = []
        for hook_id in (HOOK_ID, DOCSTRING_HOOK_ID, *ALL):
            h = hook(hook_id)
            for name in files:
                if not name or not re.search(h["files"], name) or re.search(h["exclude"], name):
                    continue
                path = ROOT / name
                if not path.is_file():
                    continue
                for n, line in enumerate(path.read_bytes().splitlines(), 1):
                    if re.search(h["entry"].encode(), line):
                        hits.append(f"{hook_id}: {name}:{n}")
        self.assertEqual(hits, [])

    def test_no_tracked_file_fails_a_name_echo_hook(self):
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True,
                               check=True).stdout.split("\0")
        hits = []
        for hook_id, check in ((COMMENTS, lambda t, n: echo_comments(t.splitlines(), n)),
                               (DOCSTRINGS, lambda t, _: echo_docstrings(t))):
            h = hook(hook_id)
            for name in files:
                path = ROOT / name
                if not name or not re.search(h["files"], name) or re.search(h["exclude"], name) or not path.is_file():
                    continue
                hits += [f"{hook_id}: {name}:{n}" for n, _ in check(path.read_text(encoding="utf-8"), name)]
        self.assertEqual(hits, [])

    def test_no_tracked_file_fails_a_pattern_hook(self):
        files = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, text=True,
                               check=True).stdout.split("\0")
        hits = []
        for hook_id, (check, _) in CHECKS.items():
            for name in files:
                path = ROOT / name
                if not name or not reads(hook_id, name) or not path.is_file():
                    continue
                lines = read_lines(path)
                hits += [f"{hook_id}: {name}:{n}" for n, _ in check(lines, name)] if lines is not None else []
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
