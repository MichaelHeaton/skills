"""Tests for scripts/run-headless-role.sh (LAB-1632: the pr-reviewer role on the headless runner).

Run: python3 -m unittest scripts.tests.test_run_headless_role -v

Real git clones local bare repositories (a url.insteadOf rewrite stands in for the git host), and a fake `claude`
on PATH records its arguments, working copy and whether a key reached it, then prints a fixture JSON result.
Nothing reaches the network. Needs bash, git and jq, which the runner image carries.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WRAPPER = ROOT / "scripts" / "run-headless-role.sh"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
HAVE_TOOLS = all(shutil.which(t) for t in ("bash", "git", "jq"))

FAKE_CLAUDE = r"""#!/usr/bin/env bash
out="$FAKE_OUT"
printf '%s\0' "$@" > "$out/args"
git rev-parse HEAD > "$out/head"
git remote > "$out/remotes"
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then echo set > "$out/key"; else echo unset > "$out/key"; fi
cat "$FAKE_RESULT"
exit "${FAKE_CODE:-0}"
"""

TOOL_SET = {
    "role": "pr-reviewer",
    "allow": ["mcp__github__pull_request_read", "mcp__github__actions_run_trigger"],
    "deny": ["Bash", "Write", "Edit"],
}


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t"})


def rev(path, ref="HEAD"):
    return subprocess.run(["git", "-C", str(path), "rev-parse", ref], check=True, capture_output=True,
                          text=True).stdout.strip()


@unittest.skipUnless(HAVE_TOOLS, "needs bash, git and jq")
class HeadlessWrapper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        origin = cls.tmp / "origin" / "MichaelHeaton"
        origin.mkdir(parents=True)

        # The skills repo: the real prompt, role and rules files, so the test reads the source of truth.
        src = cls.tmp / "src-skills"
        for rel in ("profiles/routines/pr-reviewer.md", "roles/coder.md", "rules/coordinator-agent-rules.md"):
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, src / rel)
        cls._make_repo(src, origin / "skills.git")

        # A reviewed repo with PR 7 (head one commit past main), and the sandbox for the coder role.
        work = cls.tmp / "src-infra"
        work.mkdir()
        (work / "README.md").write_text("main\n")
        cls._make_repo(work, origin / "homelab-infra.git")
        (work / "README.md").write_text("pr 7\n")
        git("commit", "-qam", "pr", cwd=work)
        git("push", "-q", str(origin / "homelab-infra.git"), "HEAD:refs/pull/7/head", cwd=work)
        cls.pr_head = rev(work)

        sandbox = cls.tmp / "src-sandbox"
        sandbox.mkdir()
        (sandbox / "README.md").write_text("sandbox\n")
        cls._make_repo(sandbox, origin / "nexus-sandbox.git")

        cls.bin = cls.tmp / "bin"
        cls.bin.mkdir()
        (cls.bin / "claude").write_text(FAKE_CLAUDE)
        (cls.bin / "claude").chmod(0o755)
        cls.tool_set = cls.tmp / "tool-set.json"
        cls.tool_set.write_text(json.dumps(TOOL_SET))
        cls.key_file = cls.tmp / "api-key"
        cls.key_file.write_text("sk-test-not-a-real-key\n")
        cls.origin = cls.tmp / "origin"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @staticmethod
    def _make_repo(src, bare):
        git("init", "-q", "-b", "main", cwd=src)
        git("add", "-A", cwd=src)
        git("commit", "-qm", "init", cwd=src)
        git("clone", "-q", "--bare", str(src), str(bare))

    def setUp(self):
        self.out = Path(tempfile.mkdtemp(dir=self.tmp))
        (self.out / "runs").mkdir()

    def run_wrapper(self, *args, result="headless-result.json", code=0, **env_over):
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "HOME": str(self.out),
            "RUN_MODE": "direct",
            "ANTHROPIC_API_KEY_FILE": str(self.key_file),
            "GIT_HOST": "github.test",
            "REPO_TOKEN_CMD": "echo token-for-$1",
            "PAUSE_CHECK_CMD": "true",
            "RUN_ROOT": str(self.out / "runs"),
            "FAKE_OUT": str(self.out),
            "FAKE_RESULT": str(FIXTURES / result),
            "FAKE_CODE": str(code),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.file://{self.origin}/.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://x-access-token@github.test/",
        }
        for k, v in env_over.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        return subprocess.run(["bash", str(WRAPPER), *args], env=env, capture_output=True, text=True, timeout=60)

    def reviewer_args(self, *extra, pr=None):
        return ("--role", "pr-reviewer", "--repo", "MichaelHeaton/homelab-infra", "--pr", pr or "7",
                "--tool-set", str(self.tool_set), "--ticket", "LAB-1632", "--skills-sha", "main", *extra)

    def claude_args(self):
        return (self.out / "args").read_text().split("\0")[:-1]

    def claude_called(self):
        return (self.out / "args").exists()

    def flag_values(self, args, flag):
        i = args.index(flag) + 1
        vals = []
        while i < len(args) and not args[i].startswith("--"):
            vals.append(args[i])
            i += 1
        return vals

    # Criterion 1: --pr, --tool-set, --allow-repo, and the routine prompt from profiles/routines/pr-reviewer.md.
    def test_reviewer_runs_with_pr_tool_set_and_routine_prompt(self):
        r = self.run_wrapper(*self.reviewer_args("--allow-repo", "MichaelHeaton/homelab-infra"))
        self.assertEqual(r.returncode, 0, r.stderr)
        args = self.claude_args()
        prompt = args[args.index("-p") + 1]
        routine = (ROOT / "profiles/routines/pr-reviewer.md").read_text()
        first_line = routine.split("```text\n", 1)[1].splitlines()[0]
        self.assertTrue(prompt.startswith(first_line))
        self.assertIn(f"<routine-fire-payload>\nMichaelHeaton/homelab-infra#7@{self.pr_head}\n</routine-fire-payload>",
                      prompt)
        self.assertNotIn("--append-system-prompt", args)      # no role or coordinator rules file for the reviewer
        self.assertEqual(self.flag_values(args, "--allowedTools"), TOOL_SET["allow"])
        self.assertEqual(self.flag_values(args, "--disallowedTools"), ["WebFetch", "WebSearch", *TOOL_SET["deny"]])
        self.assertEqual(self.flag_values(args, "--permission-mode"), ["default"])
        self.assertEqual((self.out / "head").read_text().strip(), self.pr_head)   # the PR head is checked out
        self.assertEqual((self.out / "remotes").read_text().strip(), "")          # and the remote is gone
        self.assertIn(f"pr=MichaelHeaton/homelab-infra#7@{self.pr_head}", r.stdout)

    def test_long_pr_form_sets_repo_and_head(self):
        r = self.run_wrapper("--role", "pr-reviewer", "--pr", f"MichaelHeaton/homelab-infra#7@{self.pr_head}",
                             "--tool-set", str(self.tool_set), "--skills-sha", "main")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ticket=- pr=MichaelHeaton/homelab-infra#7 ", r.stdout)

    def test_moved_head_skips_without_a_model_call(self):
        r = self.run_wrapper(*self.reviewer_args(pr=f"MichaelHeaton/homelab-infra#7@{'0' * 40}"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Skipped, nothing posted", r.stdout)
        self.assertFalse(self.claude_called())

    def test_pr_flag_errors(self):
        cases = [
            (("--pr", "07"), "--pr must be"),
            (("--pr", "MichaelHeaton/iris#7"), "--pr names MichaelHeaton/iris but --repo is"),
            (("--pr", "MichaelHeaton/homelab-infra#7@abc"), "--pr must be"),
        ]
        for extra, msg in cases:
            with self.subTest(extra=extra):
                r = self.run_wrapper("--role", "pr-reviewer", "--repo", "MichaelHeaton/homelab-infra",
                                     "--tool-set", str(self.tool_set), *extra)
                self.assertEqual(r.returncode, 2)
                self.assertIn(msg, r.stderr)
        r = self.run_wrapper("--role", "pr-reviewer", "--repo", "MichaelHeaton/homelab-infra",
                             "--tool-set", str(self.tool_set))
        self.assertEqual(r.returncode, 2)
        self.assertIn("needs --pr", r.stderr)
        self.assertFalse(self.claude_called())

    def test_flag_without_value_is_refused(self):
        for flag in ("--pr", "--tool-set", "--allow-repo"):
            with self.subTest(flag=flag):
                r = self.run_wrapper("--role", "pr-reviewer", flag)
                self.assertEqual(r.returncode, 2)
                self.assertIn(f"missing value for {flag}", r.stderr)

    def test_tool_set_is_required_and_checked(self):
        r = self.run_wrapper("--role", "pr-reviewer", "--repo", "MichaelHeaton/homelab-infra", "--pr", "7")
        self.assertEqual(r.returncode, 2)
        self.assertIn("needs --tool-set", r.stderr)
        r = self.run_wrapper(*self.reviewer_args()[:6], "--tool-set", str(self.tmp / "missing.json"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("tool set file not found", r.stderr)
        bad_sets = [
            {**TOOL_SET, "role": "coder"},
            {**TOOL_SET, "allow": []},
            {**TOOL_SET, "deny": "Bash"},
            {**TOOL_SET, "allow": ["Bash; rm -rf /"]},
        ]
        for i, bad in enumerate(bad_sets):
            with self.subTest(bad=bad):
                f = self.out / f"bad-{i}.json"
                f.write_text(json.dumps(bad))
                r = self.run_wrapper(*self.reviewer_args()[:6], "--tool-set", str(f))
                self.assertEqual(r.returncode, 2)
                self.assertIn("is not valid", r.stderr)
        self.assertFalse(self.claude_called())

    def test_allow_repo_confirms_and_never_widens(self):
        r = self.run_wrapper(*self.reviewer_args("--allow-repo", "MichaelHeaton/iris"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("is not the run's repo", r.stderr)
        r = self.run_wrapper("--role", "pr-reviewer", "--repo", "MichaelHeaton/secret-stuff", "--pr", "7",
                             "--tool-set", str(self.tool_set), "--allow-repo", "MichaelHeaton/secret-stuff")
        self.assertEqual(r.returncode, 2)
        self.assertIn("outside the reviewer scope", r.stderr)
        self.assertFalse(self.claude_called())

    def test_dry_run_prints_the_plan_and_calls_nothing(self):
        r = self.run_wrapper(*self.reviewer_args("--dry-run"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("pr=MichaelHeaton/homelab-infra#7", r.stdout)
        self.assertIn("prompt=profiles/routines/pr-reviewer.md", r.stdout)
        self.assertIn("allow=mcp__github__pull_request_read,mcp__github__actions_run_trigger", r.stdout)
        self.assertIn("deny=Bash,Write,Edit", r.stdout)
        self.assertFalse(self.claude_called())

    # Criterion 2: reviewer scope for the reviewer role only; the DEMO/sandbox fence stays for the others.
    def test_reviewer_scope_covers_the_reviewer_repos(self):
        for name in ("homelab-infra", "iris", "nexus", "skills", "platform-bootstrap", "agent-terrarium",
                     "nexus-sandbox", "agentic-workspace", "homelab-dispatch", "nexus-infra", "nexus-edge"):
            with self.subTest(repo=name):
                r = self.run_wrapper("--role", "pr-reviewer", "--repo", f"MichaelHeaton/{name}", "--pr", "7",
                                     "--tool-set", str(self.tool_set), "--dry-run")
                self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("MichaelHeaton/memory", "someone/homelab-infra", "someone/nexus-edge"):
            with self.subTest(repo=name):
                r = self.run_wrapper("--role", "pr-reviewer", "--repo", name, "--pr", "7",
                                     "--tool-set", str(self.tool_set), "--dry-run")
                self.assertEqual(r.returncode, 2)
                self.assertIn("outside the reviewer scope", r.stderr)

    def test_reviewer_scope_matches_the_reviewer_prompt(self):
        # The prompt is the source of truth: every repo it names must be in the wrapper's scope, and no more.
        prompt = (ROOT / "profiles/routines/pr-reviewer.md").read_text()
        named = re.search(r"PR reviewer agent for Michael's repositories \(([^)]*)\)", prompt)
        self.assertIsNotNone(named, "reviewer prompt no longer lists its repositories in the expected sentence")
        prompt_repos = {f"MichaelHeaton/{n.strip()}" for n in named.group(1).split(",")}
        script = (ROOT / "scripts/run-headless-role.sh").read_text()
        scope = re.search(r'^REVIEWER_REPOS="([^"]*)"', script, re.M)
        self.assertIsNotNone(scope)
        self.assertEqual(set(scope.group(1).split()), prompt_repos)

    def test_other_roles_keep_the_demo_sandbox_fence(self):
        r = self.run_wrapper("--role", "coder", "--ticket", "LAB-1632", "--repo", "MichaelHeaton/nexus-sandbox",
                             "--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("outside scope (only DEMO-*", r.stderr)
        r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo", "MichaelHeaton/skills",
                             "--dry-run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("outside scope (only MichaelHeaton/nexus-sandbox", r.stderr)
        for extra in (("--pr", "7"), ("--tool-set", str(self.tool_set)),
                      ("--allow-repo", "MichaelHeaton/nexus-sandbox")):
            with self.subTest(extra=extra):
                r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo",
                                     "MichaelHeaton/nexus-sandbox", *extra, "--dry-run")
                self.assertEqual(r.returncode, 2)
                self.assertIn("only for role pr-reviewer", r.stderr)

    def test_coder_run_is_unchanged(self):
        r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo", "MichaelHeaton/nexus-sandbox",
                             "--skills-sha", "main")
        self.assertEqual(r.returncode, 0, r.stderr)
        args = self.claude_args()
        self.assertIn("--append-system-prompt", args)
        self.assertEqual(self.flag_values(args, "--permission-mode"), ["acceptEdits"])
        self.assertEqual(self.flag_values(args, "--disallowedTools"), ["WebFetch", "WebSearch"])
        self.assertNotIn("--allowedTools", args)
        self.assertTrue(args[args.index("-p") + 1].startswith("Ticket: DEMO-121\n"))

    # Criterion 3: a missing or rejected key fails loudly and posts nothing.
    def test_missing_key_exits_non_zero_before_any_model_call(self):
        r = self.run_wrapper(*self.reviewer_args(), ANTHROPIC_API_KEY_FILE=None)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no API key configured", r.stderr)
        self.assertIn("nothing posted", r.stderr)
        self.assertFalse(self.claude_called())

    def test_empty_or_unreadable_key_exits_non_zero_before_any_model_call(self):
        empty = self.out / "empty-key"
        empty.write_text("\n")
        r = self.run_wrapper(*self.reviewer_args(), ANTHROPIC_API_KEY_FILE=str(empty))
        self.assertEqual(r.returncode, 1)
        self.assertIn("API key was empty", r.stderr)
        r = self.run_wrapper(*self.reviewer_args(), ANTHROPIC_API_KEY_FILE=str(self.out / "nope"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not read the API key file", r.stderr)
        r = self.run_wrapper(*self.reviewer_args(), ANTHROPIC_API_KEY_FILE=None, VAULT_KEY_CMD="exit 1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not read the API key", r.stderr)
        self.assertFalse(self.claude_called())

    def test_rejected_key_exits_5_with_a_clear_message(self):
        r = self.run_wrapper(*self.reviewer_args(), result="headless-result-bad-key.json", code=1)
        self.assertEqual(r.returncode, 5)
        self.assertIn("the API key was rejected", r.stderr)
        self.assertIn("nothing was posted", r.stderr)
        self.assertEqual((self.out / "key").read_text().strip(), "set")

    def test_failed_run_with_output_that_mentions_auth_is_not_a_rejected_key(self):
        # The model's own text can quote "Invalid API key" (a PR about key handling); after turns it may have posted.
        r = self.run_wrapper(*self.reviewer_args(), result="headless-result-failed-after-turns.json", code=1)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("rejected", r.stderr)
        self.assertNotIn("nothing was posted", r.stderr)

    def test_other_failures_keep_claude_exit_code(self):
        r = self.run_wrapper(*self.reviewer_args(), code=3)
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("rejected", r.stderr)

    # Criterion 4: tokens in, tokens out and cost per run, in one fixed line the launcher reads.
    def test_usage_line_from_fixture_result(self):
        r = self.run_wrapper(*self.reviewer_args())
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [l for l in r.stdout.splitlines() if l.startswith("run-headless-role: usage ")]
        self.assertEqual(len(lines), 1, r.stdout)
        line = lines[0]
        self.assertRegex(line, r"^run-headless-role: usage run=\S+-LAB-1632-pr-reviewer role=pr-reviewer "
                               r"ticket=LAB-1632 pr=MichaelHeaton/homelab-infra#7 "
                               r"tokens_in=6000 tokens_out=950 cost_usd=0\.4213$")

    def test_usage_line_when_result_is_not_json(self):
        bad = self.out / "not-json.txt"
        bad.write_text("crashed\n")
        r = self.run_wrapper(*self.reviewer_args(), FAKE_RESULT=str(bad), FAKE_CODE="1")
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"run-headless-role: usage .* tokens_in=0 tokens_out=0 cost_usd=0\n")


if __name__ == "__main__":
    unittest.main()
