"""The `language: python` hooks in comment_lint/patterns.py: section banners, broken punctuation, doubled full stops,
until-done workaround notes and history notes in code comments, and a literal backslash-n in Markdown.

The fixtures are files, one list per hook in tests/fixtures/comment_patterns.json (JSON, which no hook reads, so the
phrases they hold do not flag skills itself), each with a file name whose type picks the comment markers. Every fixture
is written to disk as UTF-8 bytes and checked through the hook's entry point, as pre-commit runs it, and only when the
hook's `files` regex reads that name. When pre-commit is installed, one more test runs the hooks with
`pre-commit try-repo` on the same files.
Run: python3 -m unittest tests.test_pattern_hooks -v
"""
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from comment_lint.patterns import CHECKS, run
from tests.test_tracker_id_hook import copy_hook_repo, hook

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = json.loads((ROOT / "tests" / "fixtures" / "comment_patterns.json").read_text(encoding="utf-8"))
MARKDOWN_ONLY = ("no-literal-newline-in-markdown",)
CODE_AND_MARKDOWN = ("no-doubled-full-stops",)
REQUIRED_TYPES = (".py", ".go", ".sh", ".yaml", ".tf", ".md")


def reads(hook_id, name):
    h = hook(hook_id)
    return re.search(h["files"], name) is not None and re.search(h.get("exclude", "(?!)"), name) is None


def write_fixtures(dest):
    out = {}
    for hook_id, cases in FIXTURES.items():
        for kind in ("fail", "pass"):
            for i, case in enumerate(cases[kind]):
                path = Path(hook_id) / f"{kind}{i}" / case[0]
                (dest / path).parent.mkdir(parents=True, exist_ok=True)
                (dest / path).write_bytes(case[1].encode("utf-8"))
                out.setdefault(hook_id, []).append((path, case[2] if kind == "fail" else []))
    return out


def reported_lines(output, path):
    return [int(n) for n in re.findall(rf"^{re.escape(str(path))}:(\d+): ", output, re.M)]


class Definitions(unittest.TestCase):
    def test_every_check_is_a_python_hook_named_by_its_console_script(self):
        scripts = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for hook_id in CHECKS:
            with self.subTest(hook=hook_id):
                h = hook(hook_id)
                self.assertEqual(h.get("language"), "python")
                self.assertEqual(h.get("entry"), hook_id)
                self.assertIn(f'\n{hook_id} = "comment_lint.patterns:', scripts)

    def test_comment_hooks_read_the_code_files_the_regex_hooks_read(self):
        base = hook()
        for hook_id in CHECKS:
            if hook_id in MARKDOWN_ONLY + CODE_AND_MARKDOWN:
                continue
            with self.subTest(hook=hook_id):
                self.assertEqual(hook(hook_id)["files"], base["files"])
                self.assertEqual(hook(hook_id)["exclude"], base["exclude"])

    def test_markdown_hooks_read_markdown_and_code_hooks_do_not(self):
        for hook_id in CHECKS:
            with self.subTest(hook=hook_id):
                self.assertEqual(reads(hook_id, "docs/notes.md"), hook_id in MARKDOWN_ONLY + CODE_AND_MARKDOWN)
                self.assertEqual(reads(hook_id, "src/app.py"), hook_id not in MARKDOWN_ONLY)

    def test_every_hook_has_fixtures(self):
        self.assertEqual(sorted(FIXTURES), sorted(CHECKS))
        for hook_id, cases in FIXTURES.items():
            with self.subTest(hook=hook_id):
                self.assertTrue(cases["fail"] and cases["pass"])


class Changelog(unittest.TestCase):
    def test_names_every_hook_and_the_package_version(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for hook_id in re.findall(r"(?m)^- id: (\S+)$", (ROOT / ".pre-commit-hooks.yaml").read_text(encoding="utf-8")):
            with self.subTest(hook=hook_id):
                self.assertIn(f"`{hook_id}`", changelog)
        version = re.search(r'(?m)^version = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(re.search(r"(?m)^## v(\S+)$", changelog).group(1), version.group(1))


class Coverage(unittest.TestCase):
    def test_fixtures_cover_each_file_type_and_non_ascii(self):
        names = [case[0] for cases in FIXTURES.values() for kind in ("fail", "pass") for case in cases[kind]]
        for suffix in REQUIRED_TYPES:
            with self.subTest(type=suffix):
                self.assertTrue(any(n.endswith(suffix) for n in names))
        for hook_id, cases in FIXTURES.items():
            with self.subTest(hook=hook_id):
                self.assertTrue(any(not case[1].isascii() for case in cases["fail"]), "no non-ASCII fail fixture")

    def test_every_fail_fixture_is_a_file_the_hook_reads(self):
        for hook_id, cases in FIXTURES.items():
            for case in cases["fail"]:
                with self.subTest(hook=hook_id, name=case[0]):
                    self.assertTrue(reads(hook_id, case[0]))


class Fixtures(unittest.TestCase):
    def test_each_fixture_reports_its_lines_through_the_entry_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            for hook_id, files in write_fixtures(Path(tmp)).items():
                for path, expected in files:
                    if not reads(hook_id, path.name):
                        continue
                    with self.subTest(hook=hook_id, file=str(path)):
                        out = io.StringIO()
                        with redirect_stdout(out):
                            rc = run(hook_id, [str(Path(tmp) / path)])
                        self.assertEqual(reported_lines(out.getvalue(), Path(tmp) / path), expected, out.getvalue())
                        self.assertEqual(rc, 1 if expected else 0)

    def test_line_numbers_count_newline_bytes_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f.py"
            path.write_bytes("x = 'a b\x0cc'\n# for now\n".encode("utf-8"))
            out = io.StringIO()
            with redirect_stdout(out):
                run("no-until-workaround-comments", [str(path)])
            self.assertEqual(reported_lines(out.getvalue(), path), [2])

    def test_a_file_that_is_not_utf8_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f.py"
            path.write_bytes(b"# for now \xff\n")
            self.assertEqual(run("no-until-workaround-comments", [str(path)]), 0)


@unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit is not installed")
class TryRepo(unittest.TestCase):
    def test_each_hook_fails_its_fail_fixtures_and_passes_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for repo in (hooks_repo, work):
                repo.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            fixtures = write_fixtures(work)
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            for hook_id, files in fixtures.items():
                with self.subTest(hook=hook_id):
                    run_ = subprocess.run(
                        ["pre-commit", "try-repo", str(hooks_repo), hook_id, "--files", *[str(p) for p, _ in files]],
                        cwd=work, capture_output=True, text=True, timeout=300)
                    self.assertEqual(run_.returncode, 1, run_.stdout + run_.stderr)
                    for path, expected in files:
                        self.assertEqual(reported_lines(run_.stdout, path), expected, run_.stdout)


if __name__ == "__main__":
    unittest.main()
