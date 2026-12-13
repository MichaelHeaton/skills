"""The regex comment hooks in .pre-commit-hooks.yaml besides the tracker-ID one: Criterion N labels, do-not-remove
labels, dates beside a decision word, and TODO or FIXME comments.

Each regex is read from the hook file and applied as pre-commit's pygrep applies it (re.search on each line, as
UTF-8 bytes). The phrases the hooks flag are built at run time, so this file holds none for the hooks to flag in skills
itself. When pre-commit is installed, one more test runs the real hooks with `pre-commit try-repo` on generated fixture
files.
Run: python3 -m unittest tests.test_comment_hooks -v
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_tracker_id_hook import HOOKS, copy_hook_repo, hook

CRITERION = "no-criterion-labels-in-comments"
REMOVE = "no-do-not-remove-comments"
DATED = "no-dated-decisions-in-comments"
TODOS = "no-todo-comments"
ALL = (CRITERION, REMOVE, DATED, TODOS)

CRIT = "Crit" + "erion"
DNR = "do not " + "remove"
W_DECIDED = "deci" + "ded"
W_AGREED, W_CHOSE, W_APPROVED, W_DECISION = "agr" + "eed", "ch" + "ose", "appr" + "oved", "deci" + "sion"
TODO, FIXME = "TO" + "DO", "FIX" + "ME"


def flagged(hook_id, line):
    return re.search(hook(hook_id)["entry"].encode(), line.encode()) is not None


class Definitions(unittest.TestCase):
    def test_each_hook_is_pygrep_with_the_tracker_hook_file_filters(self):
        base = hook()
        for hook_id in ALL:
            with self.subTest(hook=hook_id):
                h = hook(hook_id)
                self.assertEqual(h.get("id"), hook_id)
                self.assertEqual(h.get("language"), "pygrep")
                self.assertEqual(h.get("files"), base["files"])
                self.assertEqual(h.get("exclude"), base["exclude"])

    def test_hook_file_points_at_the_policy(self):
        self.assertIn("skills/comment-check/policy.md", HOOKS.read_text())


class CriterionLabels(unittest.TestCase):
    def test_labels_in_comments_fail(self):
        for line in (f"x = 1  # {CRIT} 2", f"// {CRIT.lower()} 3: keep", f"-- {CRIT.upper()} #4", f" * {CRIT[:-2]}a 1"):
            with self.subTest(line=line):
                self.assertTrue(flagged(CRITERION, line))

    def test_plain_word_and_strings_pass(self):
        for line in (f"# the {CRIT.lower()} for retry is the status code", f'label = "{CRIT} 2"', f"{CRIT} 2: done"):
            with self.subTest(line=line):
                self.assertFalse(flagged(CRITERION, line))


class DoNotRemove(unittest.TestCase):
    def test_labels_in_comments_fail(self):
        for line in (f"# {DNR}", f"x = 1  // {DNR.upper()}: used by cron", "# don't " + "remove",
                     "# don’t " + "remove this", "# dont " + "remove", f"/* {DNR} */", f"-- do  not  {'remove'}"):
            with self.subTest(line=line):
                self.assertTrue(flagged(REMOVE, line))

    def test_other_phrases_and_strings_pass(self):
        for line in ("# remove the lock when done", "# do not retry", f'msg = "{DNR}"', "# do not removed-files"):
            with self.subTest(line=line):
                self.assertFalse(flagged(REMOVE, line))


class DatedDecisions(unittest.TestCase):
    def test_a_date_and_a_decision_word_in_a_comment_fail(self):
        for line in (f"# {W_DECIDED} 2026-12-12: use the v2 API", f"x = 1  // {W_AGREED} 3 Dec 2026",
                     f"# Michael {W_CHOSE} this on Dec 3, 2026", f"-- {W_APPROVED} 12 December 2026",
                     f"# 2026-11-30 {W_DECISION}: keep retries at 3", f" * {W_DECIDED.upper()} Nov. 5 2026"):
            with self.subTest(line=line):
                self.assertTrue(flagged(DATED, line))

    def test_a_date_or_a_decision_word_alone_passes(self):
        for line in ("# the API returns dates as 2026-12-12", f"# {W_DECIDED} by the caller, not here",
                     f'note = "{W_DECIDED} 2026-12-12"', "# cert expires 3 Dec 2026"):
            with self.subTest(line=line):
                self.assertFalse(flagged(DATED, line))


class TodoComments(unittest.TestCase):
    def test_a_comment_that_starts_with_todo_or_fixme_fails(self):
        for line in (f"# {TODO}: retry on 429", f"x = 1  # {TODO}(sam) drop this", f"// {FIXME} leaks the handle",
                     f"-- {TODO} index", f"/* {FIXME} */", f" * {TODO} split this", f"#{TODO}"):
            with self.subTest(line=line):
                self.assertTrue(flagged(TODOS, line))

    def test_the_word_elsewhere_in_a_comment_or_in_code_passes(self):
        for line in (f"# the {TODO} list API returns 50 items", f"# {TODO.lower()} app settings",
                     f'status = "{TODO}"', f"{TODO}S = []", f"# {TODO}S_URL is the vendor's endpoint"):
            with self.subTest(line=line):
                self.assertFalse(flagged(TODOS, line))


@unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit is not installed")
class TryRepo(unittest.TestCase):
    def test_each_hook_fails_its_fixture_and_passes_a_clean_file(self):
        fixtures = {
            CRITERION: f"x = 1  # {CRIT} 2\n",
            REMOVE: f"x = 1  # {DNR}\ny = 2  # don’t {DNR.split()[-1]} this\n",
            DATED: f"x = 1  # {W_DECIDED} 2026-12-12\n",
            TODOS: f"x = 1  # {TODO}: retry on 429\n",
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
                (work / f"{hook_id}.py").write_text(text)
            (work / "clean.py").write_text("x = 1  # the vendor API drops the first call, so retry once\n")
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            for hook_id in ALL:
                with self.subTest(hook=hook_id):
                    run = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), hook_id, "--all-files"],
                                         cwd=work, capture_output=True, text=True, timeout=120)
                    self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                    self.assertIn(f"{hook_id}.py:1:", run.stdout)
                    if hook_id == REMOVE:
                        self.assertIn(f"{hook_id}.py:2:", run.stdout)
                    self.assertNotIn("clean.py", run.stdout)
                    others = [h for h in ALL if h != hook_id]
                    for other in others:
                        self.assertNotIn(f"{other}.py", run.stdout)
            clean = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), "--files", "clean.py"],
                                   cwd=work, capture_output=True, text=True, timeout=120)
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)


if __name__ == "__main__":
    unittest.main()
