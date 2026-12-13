"""The two `language: python` comment hooks in .pre-commit-hooks.yaml: a comment that only repeats the next line's name,
and a Python one-line docstring that only repeats its function or class name. Their code is comment_lint/echo.py.

The checks are imported and run directly, so CI needs no install. When pre-commit is installed, one more test installs
the hooks the way another repo would (`pre-commit try-repo`) and runs them on fixture files.
Run: python3 -m unittest tests.test_name_echo_hooks -v
"""
import io
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from comment_lint.echo import MARKERS, echo_comments, echo_docstrings, main_comments, main_docstrings, words
from tests.test_tracker_id_hook import copy_hook_repo, hook

ROOT = Path(__file__).resolve().parents[1]
COMMENTS = "no-name-echo-comments"
DOCSTRINGS = "no-name-echo-docstrings"
ECHO = (COMMENTS, DOCSTRINGS)

TRIPLE_QUOTE = '"' * 3


def comment_hits(text, path="f.py"):
    return [n for n, _ in echo_comments(text.splitlines(), path)]


def docstring_hits(text):
    return [name for _, name in echo_docstrings(text)]


class Definitions(unittest.TestCase):
    def test_each_hook_is_a_python_hook_named_by_its_console_script(self):
        scripts = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for hook_id in ECHO:
            with self.subTest(hook=hook_id):
                h = hook(hook_id)
                self.assertEqual(h.get("language"), "python")
                self.assertEqual(h.get("entry"), hook_id)
                self.assertIn(f'\n{hook_id} = "comment_lint.echo:', scripts)
                self.assertEqual(h.get("exclude"), hook()["exclude"])

    def test_comment_hook_reads_the_same_files_as_the_regex_hooks(self):
        self.assertEqual(hook(COMMENTS)["files"], hook()["files"])

    def test_every_file_type_the_hook_reads_has_its_comment_markers(self):
        exts = re.search(r"\\\.\(([a-z0-9|]+)\)", hook(COMMENTS)["files"]).group(1).split("|")
        self.assertEqual(sorted(MARKERS), sorted(exts))

    def test_docstring_hook_reads_python_only(self):
        self.assertEqual(hook(DOCSTRINGS)["files"], r"\.py$")


class Words(unittest.TestCase):
    def test_identifiers_and_prose_split_alike(self):
        for name, prose in (("MAX_RETRIES", "Max retries"), ("parseHTTPResponse", "parse the HTTP response"),
                            ("get_user", "Gets a user."), ("ReadConfig", "read config"), ("v2_url", "v2 URL")):
            with self.subTest(name=name):
                self.assertEqual(words(name), words(prose))


class EchoComments(unittest.TestCase):
    def test_a_comment_that_is_only_the_next_name_fails(self):
        cases = (
            ("# Max retries\nMAX_RETRIES = 3\n", "f.py"),
            ("# the parser\n\nparser = make()\n", "f.py"),
            ("    # load config\n    def load_config(self):\n", "f.py"),
            ("// ParseConfig\nfunc (c *Cfg) ParseConfig() error {\n", "f.go"),
            ("// user id\nexport const userId = 4;\n", "f.ts"),
            ("# Retry limit\nretry_limit: 3\n", "f.yaml"),
            ("# Imports\nimport os\n", "f.py"),
            ("-- cache\nlocal cache = {}\n", "f.lua"),
            ("// region\nregion = \"us-east-1\"\n", "f.tfvars"),
            ("# region\nregion = \"us-east-1\"\n", "f.tfvars"),
            ("# run\nRUN make\n", "Dockerfile"),
            ("# build\nbuild:\n", "Makefile"),
            ("# helper\nfunction helper() {}\n", "f.php"),
        )
        for text, path in cases:
            with self.subTest(text=text, path=path):
                self.assertEqual(len(comment_hits(text, path)), 1)

    def test_a_marker_that_is_not_a_comment_in_the_language_passes(self):
        cases = (
            ("class A {\n  #items = [];\n  items() { return this.#items; }\n}\n", "f.js"),
            ("class A {\n  #count = 0;\n  count() {}\n}\n", "f.ts"),
            ("#[test]\nfn test() {}\n", "f.rs"),
            ("#endif\nendif();\n", "f.c"),
            ("#region Setup\nvoid Setup() {}\n", "f.cs"),
            ("#[Route]\nfunction route() {}\n", "f.php"),
            ("# cache\nlocal cache = {}\n", "f.lua"),
            ("// cache\ncache = {}\n", "f.py"),
            ("-- cache\ncache = {}\n", "f.py"),
            ("# cache\ncache: {}\n", "f.snbt"),
            ("# cache\ncache = {}\n", "f.unknown"),
        )
        for text, path in cases:
            with self.subTest(text=text, path=path):
                self.assertEqual(comment_hits(text, path), [])

    def test_a_comment_that_says_more_than_the_name_passes(self):
        cases = (
            "# Retries cap at 3: the vendor returns 429 after that.\nMAX_RETRIES = 3\n",
            "# git binary patches need the full index line\nFULL_INDEX = True\n",
            "# Max retries\n# per host, not per request\nMAX_RETRIES = 3\n",
            "# Max retries\n",
            "x = 1  # x\n",
        )
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(comment_hits(text), [])

    def test_a_go_comment_that_says_more_than_the_name_passes(self):
        self.assertEqual(comment_hits("// ParseConfig reads the YAML file at path.\nfunc ParseConfig(path string) {}\n",
                                      "f.go"), [])

    def test_directives_doc_comments_and_shebangs_pass(self):
        cases = (("#!/usr/bin/env bash\nbash -c x\n", "f.sh"), ("# noqa\nnoqa = 1\n", "f.py"),
                 ("# type: ignore\ntype_ignore = 1\n", "f.py"), ("# -*- coding: utf-8 -*-\ncoding_utf8 = 1\n", "f.py"),
                 ("//go:embed\nvar embed string\n", "f.go"), ("/// parse\nfn parse() {}\n", "f.rs"),
                 ("//! parse\nfn parse() {}\n", "f.rs"), ("--- cache\nlocal cache = {}\n", "f.lua"),
                 ("--[[ cache\nlocal cache = {}\n", "f.lua"),
                 ("# shellcheck disable=SC2034\nshellcheck_disable = 1\n", "f.sh"))
        for text, path in cases:
            with self.subTest(text=text, path=path):
                self.assertEqual(comment_hits(text, path), [])

    def test_reports_the_comment_line(self):
        self.assertEqual(comment_hits("import os\n\n# Max retries\nMAX_RETRIES = 3\n"), [3])


class EchoDocstrings(unittest.TestCase):
    def test_a_one_line_docstring_that_is_the_name_fails(self):
        cases = (
            (f"def get_user():\n    {TRIPLE_QUOTE}Gets the user.{TRIPLE_QUOTE}\n", "get_user"),
            (f"async def fetch_page():\n    {TRIPLE_QUOTE}Fetch page{TRIPLE_QUOTE}\n", "fetch_page"),
            (f"class RetryPolicy:\n    {TRIPLE_QUOTE}A retry policy.{TRIPLE_QUOTE}\n", "RetryPolicy"),
            (f"class A:\n    def close(self):\n        {TRIPLE_QUOTE}Close.{TRIPLE_QUOTE}\n", "close"),
        )
        for text, name in cases:
            with self.subTest(text=text):
                self.assertEqual(docstring_hits(text), [name])

    def test_a_docstring_that_says_more_passes(self):
        cases = (
            f"def get_user():\n    {TRIPLE_QUOTE}Return the cached user, or None before login.{TRIPLE_QUOTE}\n",
            f"def get_user():\n    {TRIPLE_QUOTE}Get user.\n\n    Raises KeyError for an unknown id.\n"
            f"    {TRIPLE_QUOTE}\n",
            "def get_user():\n    return 1\n",
            f"{TRIPLE_QUOTE}Get user.{TRIPLE_QUOTE}\n",
            "def broken(:\n",
        )
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(docstring_hits(text), [])


class Main(unittest.TestCase):
    def run_main(self, main, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f.py"
            path.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main([str(path)])
        return rc, out.getvalue()

    def test_a_hit_exits_1_with_path_and_line(self):
        rc, out = self.run_main(main_comments, "# Max retries\nMAX_RETRIES = 3\n")
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"f\.py:1: ")
        rc, out = self.run_main(main_docstrings, f"def get_user():\n    {TRIPLE_QUOTE}Get user.{TRIPLE_QUOTE}\n")
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"f\.py:2: .*get_user")

    def test_a_clean_file_exits_0_silently(self):
        for main in (main_comments, main_docstrings):
            with self.subTest(main=main.__name__):
                self.assertEqual(self.run_main(main, "x = 1\n"), (0, ""))


@unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit is not installed")
class TryRepo(unittest.TestCase):
    def test_each_hook_fails_its_fixture_and_passes_a_clean_file(self):
        fixtures = {
            COMMENTS: "# Max retries\nMAX_RETRIES = 3\n",
            DOCSTRINGS: f"def get_user():\n    {TRIPLE_QUOTE}Get the user.{TRIPLE_QUOTE}\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for repo in (hooks_repo, work):
                repo.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            for hook_id, text in fixtures.items():
                (work / f"{hook_id.replace('-', '_')}.py").write_text(text)
            (work / "clean.py").write_text("# Retries cap at 3: the vendor returns 429 after that.\nMAX_RETRIES = 3\n")
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            for hook_id in ECHO:
                with self.subTest(hook=hook_id):
                    run = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), hook_id, "--all-files"],
                                         cwd=work, capture_output=True, text=True, timeout=300)
                    self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                    self.assertTrue(re.search(rf"{hook_id.replace('-', '_')}\.py:\d+: ", run.stdout), run.stdout)
                    self.assertNotIn("clean.py", run.stdout)
            clean = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), "--files", "clean.py"],
                                   cwd=work, capture_output=True, text=True, timeout=300)
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)


if __name__ == "__main__":
    unittest.main()
