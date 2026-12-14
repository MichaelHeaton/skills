"""The ruff rules (F, I, ARG) that repos import from skills as the `ruff-python-lint` hook and that skills runs on itself.

The shared hook carries its rules on the command line, so a repo needs no ruff config; skills' own pyproject.toml and
its local hook state the same rules, and these tests fail if the three drift or if a Python file breaks the rules.
When pre-commit is installed, one more test runs the published hook with `pre-commit try-repo` on a failing and a clean
fixture, as another repo would.
Run: python3 -m unittest tests.test_ruff_lint -v
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_tracker_id_hook import copy_hook_repo

ROOT = Path(__file__).resolve().parents[1]
HOOKS = (ROOT / ".pre-commit-hooks.yaml").read_text(encoding="utf-8")
CONFIG = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
PYPROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
LINT = (ROOT / ".woodpecker" / "lint.yaml").read_text(encoding="utf-8")


def shared_hook():
    return HOOKS[HOOKS.index("- id: ruff-python-lint"):]


class SharedHook(unittest.TestCase):
    def test_pins_one_ruff_version_in_the_shared_and_the_local_hook(self):
        pins = re.findall(r"ruff==(\d+\.\d+\.\d+)", shared_hook()) + re.findall(r"ruff==(\d+\.\d+\.\d+)", CONFIG)
        self.assertEqual(len(pins), 2)
        self.assertEqual(len(set(pins)), 1)

    def test_selects_the_same_rules_and_line_length_as_pyproject(self):
        rules = re.search(r'(?m)^select = \["([^]]+)"\]$', PYPROJECT).group(1).replace('", "', ",")
        length = re.search(r"(?m)^line-length = (\d+)$", PYPROJECT).group(1)
        entry = re.search(r"(?m)^  entry: (ruff check .*)$", shared_hook()).group(1)
        self.assertIn(f"--select {rules} ", entry + " ")
        self.assertIn(f"--line-length {length}", entry)

    def test_the_local_hook_runs_on_python_files(self):
        self.assertIn("      - id: ruff\n", CONFIG)
        self.assertIn("types: [python]", CONFIG)

    def test_the_lint_pipeline_runs_every_hook_in_the_config(self):
        self.assertIn("pre_commit run --all-files", LINT)


BAD = {"unused_import.py": "import os\n",
       "unsorted_imports.py": "import sys\nimport json\n\nprint(sys, json)\n",
       "unused_argument.py": "def f(a, b):\n    return a\n"}
GOOD = "import sys\n\nprint(sys)\n"


class PreCommit(unittest.TestCase):
    @unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit or git is not installed")
    def test_the_published_hook_fails_each_bad_file_and_passes_a_good_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for r in (hooks_repo, work):
                r.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=r, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            for name, text in {**BAD, "clean.py": GOOD}.items():
                (work / name).write_text(text, encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            for name, rc in [*((n, 1) for n in BAD), ("clean.py", 0)]:
                with self.subTest(file=name):
                    r = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), "ruff-python-lint", "--files", name],
                                       cwd=work, capture_output=True, text=True, timeout=300)
                    self.assertEqual(r.returncode, rc, r.stdout + r.stderr)


class RepoIsClean(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ruff"), "ruff is not installed; the lint pipeline runs it through pre-commit")
    def test_no_python_file_breaks_the_rules(self):
        done = subprocess.run(["ruff", "check", "--no-cache", "--output-format", "concise", str(ROOT)],
                              capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
