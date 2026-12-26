"""The Claude Code Stop hook in hooks/pre_commit_stop.py.

Each test makes a scratch git repo and puts a stand-in `pre-commit` on PATH that records its arguments and exits
with a chosen code, so CI needs no install. The registration in .claude/settings.json is checked too.
Run: python3 -m unittest tests.test_pre_commit_stop_hook -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "pre_commit_stop.py"
SETTINGS = ROOT / ".claude" / "settings.json"

FAKE = """#!/bin/sh
printf '%s\\n' "$@" > "$FAKE_ARGS"
echo "trailing-whitespace....Failed (report from the stand-in)"
exit "$FAKE_EXIT"
"""


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class StopHook(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "test")
        (self.repo / "kept.py").write_text("a = 1\n")
        (self.repo / "gone.py").write_text("b = 1\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "base")
        bindir = self.tmp / "bin"
        bindir.mkdir()
        fake = bindir / "pre-commit"
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.args_file = self.tmp / "args"
        self.env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "FAKE_ARGS": str(self.args_file)}

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def config(self):
        (self.repo / ".pre-commit-config.yaml").write_text("repos: []\n")

    def change(self):
        (self.repo / "kept.py").write_text("a = 2\n")
        (self.repo / "gone.py").unlink()
        (self.repo / "staged.py").write_text("c = 1\n")
        self.git("add", "staged.py")
        (self.repo / "new file.py").write_text("d = 1\n")

    def run_hook(self, exit_code=0, stop_hook_active=False, cwd=None):
        event = {"hook_event_name": "Stop", "cwd": str(cwd or self.repo), "stop_hook_active": stop_hook_active}
        return subprocess.run(
            [sys.executable, str(HOOK)],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env={**self.env, "FAKE_EXIT": str(exit_code)},
        )

    def ran_with(self):
        return self.args_file.read_text().splitlines() if self.args_file.exists() else None

    def test_failing_hook_exits_2_with_the_report(self):
        self.config()
        self.change()
        result = self.run_hook(exit_code=1)
        self.assertEqual(result.returncode, 2)
        self.assertIn("pre-commit failed on the changed files", result.stderr)
        self.assertIn("report from the stand-in", result.stderr)

    def test_passing_run_exits_0(self):
        self.config()
        self.change()
        result = self.run_hook(exit_code=0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_runs_on_changed_staged_and_untracked_files_not_deleted_ones(self):
        self.config()
        self.change()
        self.run_hook()
        self.assertEqual(
            self.ran_with(), ["run", "--files", ".pre-commit-config.yaml", "kept.py", "new file.py", "staged.py"]
        )

    def test_second_attempt_with_stop_hook_active_exits_0_without_running(self):
        self.config()
        self.change()
        result = self.run_hook(exit_code=1, stop_hook_active=True)
        self.assertEqual(result.returncode, 0)
        self.assertIsNone(self.ran_with())

    def test_no_config_exits_0_without_running(self):
        self.change()
        result = self.run_hook(exit_code=1)
        self.assertEqual(result.returncode, 0)
        self.assertIsNone(self.ran_with())

    def test_no_changed_files_exits_0_without_running(self):
        self.config()
        self.git("add", ".pre-commit-config.yaml")
        self.git("commit", "-q", "-m", "config")
        result = self.run_hook(exit_code=1)
        self.assertEqual(result.returncode, 0)
        self.assertIsNone(self.ran_with())

    def test_committed_changes_are_not_checked(self):
        self.config()
        self.git("add", ".pre-commit-config.yaml")
        self.git("commit", "-q", "-m", "config")
        (self.repo / "kept.py").write_text("a = 3\n")
        self.git("commit", "-q", "-am", "local work")
        result = self.run_hook(exit_code=1)
        self.assertEqual(result.returncode, 0)
        self.assertIsNone(self.ran_with())

    def test_subfolder_cwd_runs_at_the_top_level(self):
        self.config()
        self.change()
        sub = self.repo / "sub"
        sub.mkdir()
        result = self.run_hook(exit_code=1, cwd=sub)
        self.assertEqual(result.returncode, 2)
        self.assertIn("kept.py", self.ran_with())

    def test_outside_a_git_repo_exits_0(self):
        result = self.run_hook(exit_code=1, cwd=self.tmp)
        self.assertEqual(result.returncode, 0)
        self.assertIsNone(self.ran_with())

    def test_missing_pre_commit_exits_0_with_a_note(self):
        self.config()
        self.change()
        gitonly = self.tmp / "gitonly"
        gitonly.mkdir()
        (gitonly / "git").symlink_to(shutil.which("git"))
        env = {**self.env, "PATH": str(gitonly), "PYTHONNOUSERSITE": "1"}
        probe = subprocess.run([sys.executable, "-c", "import pre_commit"], capture_output=True, env=env)
        if probe.returncode == 0:
            self.skipTest("pre-commit is importable from this python, so it cannot be missing")
        event = {"cwd": str(self.repo), "stop_hook_active": False}
        result = subprocess.run(
            [sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True, env=env
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("pre-commit is not installed", result.stderr)


def registered_command():
    settings = json.loads(SETTINGS.read_text())
    commands = [h["command"] for group in settings["hooks"]["Stop"] for h in group["hooks"]]
    assert len(commands) == 1, commands
    return commands[0]


class Registration(unittest.TestCase):
    def test_settings_register_the_script_as_a_stop_hook(self):
        command = registered_command()
        self.assertIn('"$CLAUDE_PROJECT_DIR/hooks/pre_commit_stop.py"', command)
        self.assertIn('"$CLAUDE_PROJECT_DIR/skills/hooks/pre_commit_stop.py"', command)

    def run_registered(self, project_dir):
        event = {"cwd": str(project_dir), "stop_hook_active": True}
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir)}
        return subprocess.run(
            ["sh", "-c", registered_command()], input=json.dumps(event), capture_output=True, text=True, env=env
        )

    def test_registered_command_finds_the_script_in_both_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for project_dir in (Path(tmp) / "skills", Path(tmp)):
                with self.subTest(project_dir=project_dir.name):
                    hooks = Path(tmp) / "skills" / "hooks"
                    hooks.mkdir(parents=True, exist_ok=True)
                    (hooks / "pre_commit_stop.py").write_text("import sys\nsys.exit(7)\n")
                    self.assertEqual(self.run_registered(project_dir).returncode, 7)

    def test_registered_command_does_nothing_without_the_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_registered(Path(tmp))
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stderr, "")

    def test_readme_names_the_user_settings_load_step(self):
        text = " ".join((ROOT / "README.md").read_text().split())
        self.assertIn("~/.claude/settings.json", text)
        self.assertNotIn("the coder and PR reviewer routines included", text)

    def test_coder_lints_committed_work_as_ci_does_before_building_a_patch(self):
        for rel in ("roles/coder.md", "profiles/routines/coder.md"):
            with self.subTest(file=rel):
                text = " ".join((ROOT / rel).read_text().split())
                self.assertIn("scripts/pre_push_gate.py", text)
                self.assertIn("pre-commit run --from-ref origin/<base> --to-ref HEAD", text)
                self.assertNotIn("pre-commit run --files <changed files>", text)

    def test_the_reason_the_hook_is_not_enough_is_recorded(self):
        for rel in ("roles/coder.md", "docs/decisions/coder-routine.md"):
            with self.subTest(file=rel):
                self.assertIn("hooks/pre_commit_stop.py", (ROOT / rel).read_text())

    def test_script_is_not_committed_as_executable(self):
        # Agent Author PR refuses a new executable file, so the settings call it through python3.
        out = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-s", "hooks/pre_commit_stop.py"], capture_output=True, text=True
        )
        self.assertFalse(out.stdout.startswith("100755"), out.stdout)

if __name__ == "__main__":
    unittest.main()
