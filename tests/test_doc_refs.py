"""The doc reference hooks in comment_lint/docrefs.py: a missing path or link in Markdown, a make target the root
Makefile lacks, and a check script no pipeline names.

Each case builds a small repository in a temp folder and runs the hook's entry point from its root, as pre-commit does.
When pre-commit is installed, one more test runs the hooks with `pre-commit try-repo`. The last class runs the hooks on
this repository's own files.
Run: python3 -m unittest tests.test_doc_refs -v
"""
import io
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path

from comment_lint import docrefs
from tests.test_tracker_id_hook import copy_hook_repo, hook

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ("doc-paths-exist", "doc-make-targets-exist", "check-scripts-wired-in")
SELF_EXCLUDE = re.compile(
    r"^docs/inventory/|^skills/(ask-matt|code-review|domain-modeling|implement|improve-codebase-architecture"
    r"|setup-matt-pocock-skills|grilling)/|/references/(provenance|adaptation)\.md$")


def build(tree):
    tmp = tempfile.mkdtemp()
    for name, text in tree.items():
        path = Path(tmp) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    return tmp


@contextmanager
def repo(tree):
    tmp, here = build(tree), os.getcwd()
    os.chdir(tmp)
    try:
        yield tmp
    finally:
        os.chdir(here)
        shutil.rmtree(tmp)


def run(fn, tree, paths):
    out = io.StringIO()
    with repo(tree), redirect_stdout(out):
        rc = fn(paths)
    return rc, out.getvalue()


def missing(tree, doc="README.md"):
    rc, out = run(docrefs.run_paths, tree, [doc])
    return rc, re.findall(rf"^{re.escape(doc)}:(\d+): .*: (\S+)$", out, re.M)


def missing_targets(tree, doc="README.md"):
    rc, out = run(docrefs.run_make_targets, tree, [doc])
    return rc, re.findall(rf"^{re.escape(doc)}:(\d+): .*: (\S+)$", out, re.M)


class Definitions(unittest.TestCase):
    def test_each_hook_is_a_python_hook_named_by_its_console_script(self):
        scripts = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for hook_id in HOOKS:
            with self.subTest(hook=hook_id):
                h = hook(hook_id)
                self.assertEqual((h.get("language"), h.get("entry")), ("python", hook_id))
                self.assertIn(f'\n{hook_id} = "comment_lint.docrefs:', scripts)

    def test_markdown_hooks_read_markdown_and_the_check_hook_reads_check_scripts(self):
        for hook_id, name, expected in (
                ("doc-paths-exist", "docs/a.md", True), ("doc-paths-exist", "a.py", False),
                ("doc-make-targets-exist", "README.md", True), ("doc-make-targets-exist", "a.yaml", False),
                ("check-scripts-wired-in", "scripts/check_x.py", True),
                ("check-scripts-wired-in", "scripts/x.py", False),
                ("check-scripts-wired-in", "scripts/sub/check_x.py", False)):
            with self.subTest(hook=hook_id, name=name):
                self.assertEqual(re.search(hook(hook_id)["files"], name) is not None, expected)


class Paths(unittest.TestCase):
    def test_a_missing_relative_link_fails_and_an_existing_one_passes(self):
        self.assertEqual(missing({"README.md": "See [a](docs/a.md).\n"}), (1, [("1", "docs/a.md")]))
        self.assertEqual(missing({"README.md": "See [a](docs/a.md#part).\n", "docs/a.md": "x\n"}), (0, []))

    def test_a_link_resolves_from_the_docs_folder_only_but_a_backticked_path_also_from_above(self):
        tree = {"skills/s/SKILL.md": "[r](references/r.md) `references/r.md`\n", "skills/s/references/r.md": "x\n"}
        self.assertEqual(missing(tree, "skills/s/SKILL.md"), (0, []))
        tree = {"docs/decisions/x.md": "[a](lib/a.py)\n", "lib/a.py": "x\n"}
        self.assertEqual(missing(tree, "docs/decisions/x.md"), (1, [("1", "lib/a.py")]))
        tree = {"docs/decisions/x.md": "[a](/lib/a.py) `lib/a.py`\n", "lib/a.py": "x\n"}
        self.assertEqual(missing(tree, "docs/decisions/x.md"), (0, []))
        tree = {"docs/a.md": "[b](b.md) [c](../c.md)\n", "docs/b.md": "x\n", "c.md": "x\n"}
        self.assertEqual(missing(tree, "docs/a.md"), (0, []))

    def test_links_that_are_not_repo_paths_pass(self):
        text = "[u](https://x.example/a.md) [m](mailto:a@b.c) [h](#top) [p](//x.example/a.md)\n"
        self.assertEqual(missing({"README.md": text}), (0, []))

    def test_a_missing_image_fails(self):
        self.assertEqual(missing({"README.md": "![d](img/d.png)\n"}), (1, [("1", "img/d.png")]))

    def test_a_backticked_path_with_a_known_extension_fails_when_missing(self):
        self.assertEqual(missing({"README.md": "Run `scripts/x.py` now.\n"}), (1, [("1", "scripts/x.py")]))
        self.assertEqual(missing({"README.md": "Run `scripts/x.py:12`.\n", "scripts/x.py": "x\n"}), (0, []))

    def test_a_backticked_path_under_a_top_level_folder_fails_when_missing(self):
        tree = {"README.md": "See `docs/gone` and `docs/here/`.\n", "docs/here/a.md": "x\n"}
        self.assertEqual(missing(tree), (1, [("1", "docs/gone")]))

    def test_tokens_that_are_not_paths_pass(self):
        text = "`a/b` `and/or` `a b/c.md` `docs/*.md` `<dir>/x.md` `$HOME/x.md` `https://x.example/a.md` `x.md` `v1.2/x`\n"
        self.assertEqual(missing({"README.md": text}), (0, []))

    def test_fenced_code_and_ignored_lines_are_not_read(self):
        text = "```\n[a](gone.md) `scripts/gone.py`\n```\n`scripts/gone.py` <!-- doc-refs: ignore -->\n"
        self.assertEqual(missing({"README.md": text}), (0, []))
        text = "<!-- doc-refs: ignore -->\n`scripts/gone.py`\n`scripts/other.py`\n"
        self.assertEqual(missing({"README.md": text}), (1, [("3", "scripts/other.py")]))

    def test_the_allow_file_names_paths_that_are_meant(self):
        tree = {"README.md": "`gitops/x.yaml` `scripts/lint.sh` `scripts/other.py`\n",
                ".doc-refs-allow": "# other repos\ngitops/*  # a pattern\nscripts/lint.sh\n"}
        self.assertEqual(missing(tree), (1, [("1", "scripts/other.py")]))

    def test_a_non_ascii_doc_and_a_non_utf8_doc(self):
        self.assertEqual(missing({"README.md": "Ünï `scripts/ü.py`\n"}), (1, [("1", "scripts/ü.py")]))
        rc, _ = run(docrefs.run_paths, {"README.md": "x\n"}, ["gone.md"])
        self.assertEqual(rc, 0)

    def test_line_numbers_count_newline_bytes_only(self):
        self.assertEqual(missing({"README.md": "a\x0cb\n`scripts/x.py`\n"}), (1, [("2", "scripts/x.py")]))


class MakeTargets(unittest.TestCase):
    MAKEFILE = ".PHONY: test\ntest:\n\techo\nbuild lint: deps\n\techo\nVAR := x\n%.o: %.c\n"

    def test_a_target_the_makefile_lacks_fails(self):
        tree = {"README.md": "Run `make deploy`.\n", "Makefile": self.MAKEFILE}
        self.assertEqual(missing_targets(tree), (1, [("1", "deploy")]))

    def test_targets_the_makefile_has_pass(self):
        tree = {"README.md": "`make test` and `make -s lint` and `make build VAR=1`\n", "Makefile": self.MAKEFILE}
        self.assertEqual(missing_targets(tree), (0, []))

    def test_no_makefile_means_every_target_is_missing(self):
        self.assertEqual(missing_targets({"README.md": "`make test`\n"}), (1, [("1", "test")]))

    def test_a_fenced_command_is_read_and_fenced_prose_is_not(self):
        text = "```sh\n$ make deploy\ncd x && make test\nmake sure the CI passes\n```\n"
        self.assertEqual(missing_targets({"README.md": text, "Makefile": self.MAKEFILE}), (1, [("2", "deploy")]))

    def test_prose_and_a_span_that_only_mentions_make_pass(self):
        text = "Please make deploy happen. Use `make` alone, or `to make sure`, or `makefile`.\n"
        self.assertEqual(missing_targets({"README.md": text, "Makefile": self.MAKEFILE}), (0, []))

    def test_ignore_marker_and_allow_file(self):
        tree = {"README.md": "`make a` <!-- doc-refs: ignore -->\n`make b`\n\n`make c`\n", "Makefile": self.MAKEFILE,
                ".doc-refs-allow": "make b\n"}
        self.assertEqual(missing_targets(tree), (1, [("4", "c")]))


class WiredIn(unittest.TestCase):
    def check(self, tree, paths):
        rc, out = run(docrefs.run_wired_in, tree, paths)
        return rc, re.findall(r"^(\S+):1: ", out, re.M)

    def test_a_script_no_pipeline_names_fails(self):
        tree = {"scripts/check_a.py": "x\n", ".woodpecker/ci.yaml": "commands:\n  - echo hi\n"}
        self.assertEqual(self.check(tree, ["scripts/check_a.py"]), (1, ["scripts/check_a.py"]))

    def test_a_script_a_woodpecker_or_github_file_names_passes(self):
        tree = {"scripts/check_a.py": "x\n", "scripts/check_b.py": "x\n",
                ".woodpecker/ci.yaml": "  - python3 scripts/check_a.py\n",
                ".github/workflows/x.yml": "run: python3 check_b.py\n"}
        self.assertEqual(self.check(tree, ["scripts/check_a.py", "scripts/check_b.py"]), (0, []))

    def test_no_pipeline_folder_fails(self):
        self.assertEqual(self.check({"scripts/check_a.py": "x\n"}, ["scripts/check_a.py"])[0], 1)

    def test_a_longer_name_is_not_a_match(self):
        for named in ("scripts/check_a.pyc", "scripts/pre_check_a.py", "scripts/check_a.py.bak"):
            tree = {"scripts/check_a.py": "x\n", ".woodpecker/ci.yaml": f"  - python3 {named}\n"}
            self.assertEqual(self.check(tree, ["scripts/check_a.py"])[0], 1, named)
        tree = {"scripts/check_a.py": "x\n", ".woodpecker/ci.yaml": "  - python3 scripts/check_a.py --x\n"}
        self.assertEqual(self.check(tree, ["scripts/check_a.py"])[0], 0)


@unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit is not installed")
class TryRepo(unittest.TestCase):
    def test_each_hook_fails_a_bad_file_and_passes_a_good_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for r in (hooks_repo, work):
                r.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=r, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            files = {"bad.md": "[a](gone.md) `make gone`\n", "good.md": "[g](good.md)\n",
                     "scripts/check_bad.py": "x\n", "scripts/check_good.py": "x\n",
                     ".woodpecker/ci.yaml": "  - python3 scripts/check_good.py\n", "Makefile": "test:\n\ttrue\n"}
            for name, text in files.items():
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_bytes(text.encode("utf-8"))
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            cases = {"doc-paths-exist": ("bad.md", "good.md"), "doc-make-targets-exist": ("bad.md", "good.md"),
                     "check-scripts-wired-in": ("scripts/check_bad.py", "scripts/check_good.py")}
            for hook_id, (bad, good) in cases.items():
                for name, rc in ((bad, 1), (good, 0)):
                    with self.subTest(hook=hook_id, file=name):
                        r = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), hook_id, "--files", name],
                                           cwd=work, capture_output=True, text=True, timeout=300)
                        self.assertEqual(r.returncode, rc, r.stdout + r.stderr)


class Repository(unittest.TestCase):
    def tracked(self, pattern):
        out = subprocess.run(["git", "ls-files", "-z", pattern], cwd=ROOT, capture_output=True, text=True, check=True)
        return [p for p in out.stdout.split("\0") if p and not SELF_EXCLUDE.search(p)]

    def run_here(self, fn, paths):
        here, out = os.getcwd(), io.StringIO()
        os.chdir(ROOT)
        try:
            with redirect_stdout(out):
                rc = fn(paths)
        finally:
            os.chdir(here)
        return rc, out.getvalue()

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_this_repos_docs_name_only_paths_and_targets_that_exist(self):
        docs = self.tracked("*.md")
        for fn in (docrefs.run_paths, docrefs.run_make_targets):
            with self.subTest(hook=fn.__name__):
                self.assertEqual(self.run_here(fn, docs), (0, ""))

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_every_check_script_here_is_named_by_a_pipeline(self):
        scripts = [p for p in self.tracked("scripts/check_*.py") if re.search(hook("check-scripts-wired-in")["files"], p)]
        self.assertEqual(self.run_here(docrefs.run_wired_in, scripts), (0, ""))


if __name__ == "__main__":
    unittest.main()
