"""The `no-tracker-ids-in-comments` hook in .pre-commit-hooks.yaml.

The regex and the file filters are read from the hook file and applied the way pre-commit's pygrep applies them
(re.search on each line), so CI needs no install. When pre-commit is installed, one more test runs the real hook
with `pre-commit try-repo` on a scratch repo.
Run: python3 -m unittest tests.test_tracker_id_hook -v
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".pre-commit-hooks.yaml"
DECISION = ROOT / "docs" / "decisions" / "tracker-ids-in-comments.md"
HOOK_ID = "no-tracker-ids-in-comments"

# Built at run time so this file holds no literal tracker ID for the hook itself to flag.
ID = "LAB" + "-123"


def hook(hook_id=HOOK_ID):
    """A hook's top-level keys, from its `- id:` line to the next hook (single-quoted or bare values only; `''` in a
    single-quoted value is one quote, as in YAML)."""
    out, inside = {}, False
    for line in HOOKS.read_text(encoding="utf-8").splitlines():
        if line.startswith("- id:"):
            inside = line.split(":", 1)[1].strip() == hook_id
        if inside:
            m = re.match(r"^[- ] (\w+): ('(.*)'|.*)$", line)
            if m:
                out[m.group(1)] = m.group(3).replace("''", "'") if m.group(3) is not None else m.group(2).strip()
    return out


def copy_hook_repo(dest):
    for src in (HOOKS, ROOT / "pyproject.toml", *sorted((ROOT / "comment_lint").glob("*.py"))):
        target = dest / src.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, target)


def flagged(line):
    return re.search(hook()["entry"], line) is not None


def checked(path):
    h = hook()
    return re.search(h["files"], path) is not None and re.search(h["exclude"], path) is None


class HookDefinition(unittest.TestCase):
    def test_hook_is_pygrep(self):
        h = hook()
        self.assertEqual(h.get("id"), HOOK_ID)
        self.assertEqual(h.get("language"), "pygrep")

    def test_known_prefixes_are_listed(self):
        for prefix in ("CP", "LAB", "NEXUS", "PRJ", "SKILLS"):
            with self.subTest(prefix=prefix):
                self.assertTrue(flagged(f"# see {prefix}-7"))


class CommentStyles(unittest.TestCase):
    def test_hash_comment_with_id_fails(self):
        self.assertTrue(flagged(f"x = 1  # fixed in {ID}"))

    def test_hash_plain_comment_passes(self):
        self.assertFalse(flagged("x = 1  # retry once, the API drops the first call"))

    def test_slash_comment_with_id_fails(self):
        self.assertTrue(flagged(f"const x = 1; // {ID}: keep the old name"))

    def test_slash_plain_comment_passes(self):
        self.assertFalse(flagged("const x = 1; // keep the old name for callers"))

    def test_dash_comment_with_id_fails(self):
        self.assertTrue(flagged(f"SELECT 1; -- added for {ID}"))

    def test_dash_plain_comment_passes(self):
        self.assertFalse(flagged("SELECT 1; -- the view needs one row"))

    def test_block_comment_with_id_fails(self):
        self.assertTrue(flagged(f"/* {ID} */"))
        self.assertTrue(flagged(f" * from {ID}"))

    def test_comment_at_line_start_fails(self):
        self.assertTrue(flagged(f"# {ID}"))
        self.assertTrue(flagged(f"    // {ID}"))


class NotComments(unittest.TestCase):
    def test_string_literal_with_id_passes(self):
        self.assertFalse(flagged(f'ref = "{ID}"'))
        self.assertFalse(flagged(f"key: {ID}"))

    def test_url_with_id_passes(self):
        self.assertFalse(flagged(f'url = "https://tracker.example/tickets/{ID}"'))

    def test_flag_with_id_passes(self):
        self.assertFalse(flagged(f"run.sh --ticket {ID}"))

    def test_unknown_prefix_passes(self):
        self.assertFalse(flagged("# see SHA-256 and ABC-123"))

    def test_marker_inside_string_is_a_documented_limit(self):
        self.assertTrue(flagged(f'msg = "see # {ID}"'))
        self.assertIn("Known limit:", DECISION.read_text())


class Files(unittest.TestCase):
    def test_code_and_config_are_checked(self):
        for path in ("a.py", "cmd/main.go", "run.sh", "ci.yaml", "ci.yml", "app.ts", "app.js", "main.tf",
                     "quests/q.snbt", "Dockerfile", "image/ci.Dockerfile", "Makefile", "packs/p/Makefile",
                     "GNUmakefile", "rules.mk", "page.tmpl", "conf.j2", "setup.cfg", "tox.ini", "nginx.conf"):
            with self.subTest(path=path):
                self.assertTrue(checked(path))

    def test_markdown_and_docs_are_not_checked(self):
        for path in ("README.md", "docs/decisions/x.md", "docs/example.py", "docs/Makefile", "Makefile.md"):
            with self.subTest(path=path):
                self.assertFalse(checked(path))


@unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit is not installed")
class TryRepo(unittest.TestCase):
    def test_real_hook_flags_only_the_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for repo in (hooks_repo, work):
                repo.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            (work / "bad.py").write_text(f"x = 1  # {ID}\n")
            (work / "good.py").write_text(f'x = "{ID}"  # plain comment\n')
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            run = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), HOOK_ID, "--all-files"],
                                 cwd=work, capture_output=True, text=True, timeout=120)
            self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
            self.assertIn("bad.py:1:", run.stdout)
            self.assertNotIn("good.py", run.stdout)


if __name__ == "__main__":
    unittest.main()
