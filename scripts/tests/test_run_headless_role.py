"""Tests for scripts/run-headless-role.sh (the pr-reviewer role on the headless runner).

Run: python3 -m unittest scripts.tests.test_run_headless_role -v

Real git clones local bare repositories (a url.insteadOf rewrite stands in for the git host), and a fake `claude`
on PATH records its arguments, working copy and whether a key reached it, then prints a fixture JSON result.
Nothing reaches the network. Needs bash, git and jq, which the runner image carries; the API reviewer tests
also need curl, and use a local HTTP server standing in for the GitHub API and the n8n reviewer-post hook.
"""
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WRAPPER = ROOT / "scripts" / "run-headless-role.sh"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
HAVE_TOOLS = all(shutil.which(t) for t in ("bash", "git", "jq"))
HAVE_CURL = shutil.which("curl") is not None

FAKE_CLAUDE = r"""#!/usr/bin/env bash
out="$FAKE_OUT"
printf '%s\0' "$@" > "$out/args"
git rev-parse HEAD > "$out/head"
git remote > "$out/remotes"
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then echo set > "$out/key"; else echo unset > "$out/key"; fi
a=("$@")
for ((i = 0; i < ${#a[@]}; i++)); do
  case "${a[i]}" in
    --mcp-config) cp "${a[i+1]}" "$out/mcp.json";;
    --add-dir) [ "$(basename "${a[i+1]}")" != pr-data ] || cp -r "${a[i+1]}" "$out/pr-data";;
  esac
done
# The API reviewer tests drive the generated MCP servers the way Claude Code would.
if [ -f "$out/mcp.json" ] && [ "$(jq -r '.mcpServers.iris.headersHelper // empty' "$out/mcp.json")" != "" ]; then
  bash -c "$(jq -r '.mcpServers.iris.headersHelper' "$out/mcp.json")" > "$out/helper-out" 2>&1 || true
fi
if [ -n "${FAKE_MCP_IN:-}" ]; then
  mapfile -t sargs < <(jq -r '.mcpServers.review.args[]' "$out/mcp.json")
  "$(jq -r '.mcpServers.review.command' "$out/mcp.json")" "${sargs[@]}" < "$FAKE_MCP_IN" > "$out/mcp-out" 2> "$out/mcp-err"
fi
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
        reads = re.search(r"^reads: \[([^\]]*)\]$", (ROOT / "roles/coder.md").read_text(), re.M).group(1)
        for rel in {"profiles/routines/pr-reviewer.md", "roles/coder.md", "rules/coordinator-agent-rules.md",
                    *(r.strip() for r in reads.split(","))}:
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
                "--tool-set", str(self.tool_set), "--ticket", "EX-1632", "--skills-sha", "main", *extra)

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

    # --pr, --tool-set, --allow-repo, and the routine prompt from profiles/routines/pr-reviewer.md.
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

    # Reviewer scope for the reviewer role only; the DEMO/sandbox fence stays for the others.
    def test_reviewer_scope_covers_the_reviewer_repos(self):
        for name in ("homelab-infra", "iris", "nexus", "skills", "platform-bootstrap", "agent-terrarium",
                     "nexus-sandbox", "agentic-workspace", "homelab-dispatch", "nexus-infra", "nexus-edge",
                     "harness-mods", "my-workbench", "minecraft-modpack-cp-verdant"):
            name = f"MichaelHeaton/{name}"
            with self.subTest(repo=name):
                r = self.run_wrapper("--role", "pr-reviewer", "--repo", name, "--pr", "7",
                                     "--tool-set", str(self.tool_set), "--dry-run")
                self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("SpecterRealm/minecraft-packforge",):
            with self.subTest(repo=name):
                r = self.run_wrapper("--role", "pr-reviewer", "--pr", f"{name}#7",
                                     "--tool-set", str(self.tool_set), "--dry-run")
                self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("MichaelHeaton/memory", "someone/homelab-infra", "someone/nexus-edge",
                     "MichaelHeaton/minecraft-packforge", "SpecterRealm/homelab-infra"):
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
        prompt_repos = {n.strip() for n in named.group(1).split(",")}
        script = (ROOT / "scripts/run-headless-role.sh").read_text()
        scope = re.search(r'^REVIEWER_REPOS="([^"]*)"', script, re.M)
        self.assertIsNotNone(scope)
        self.assertEqual(set(scope.group(1).split()), prompt_repos)

    def test_reviewer_repo_lists_are_equal_in_all_three_places(self):
        # The routine prompt, the managed-agent prompt and the wrapper's scope must list the same repositories.
        routine = (ROOT / "profiles/routines/pr-reviewer.md").read_text()
        managed = (ROOT / "profiles/managed-agents/agents/pr-reviewer.md").read_text()
        script = (ROOT / "scripts/run-headless-role.sh").read_text()
        r = re.search(r"PR reviewer agent for Michael's repositories \(([^)]*)\)", routine)
        m = re.search(r"For each repository in ([^()]*?) \(each named owner/name", managed)
        s = re.search(r'^REVIEWER_REPOS="([^"]*)"', script, re.M)
        self.assertTrue(r and m and s, "a reviewer repo list is missing or reworded")
        from_routine = {n.strip() for n in r.group(1).split(",")}
        from_managed = {n.strip() for n in m.group(1).split(",")}
        from_script = set(s.group(1).split())
        self.assertEqual(from_routine, from_managed)
        self.assertEqual(from_routine, from_script)
        for name in from_routine:
            self.assertRegex(name, r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$", "a reviewer repo is not named owner/name")
        self.assertTrue({"MichaelHeaton/harness-mods", "MichaelHeaton/nexus-infra", "MichaelHeaton/nexus-edge",
                         "MichaelHeaton/minecraft-modpack-cp-verdant", "SpecterRealm/minecraft-packforge"}
                        <= from_routine)

    def test_other_roles_keep_the_demo_sandbox_fence(self):
        r = self.run_wrapper("--role", "coder", "--ticket", "EX-1632", "--repo", "MichaelHeaton/nexus-sandbox",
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

    def test_coder_run_gets_every_file_the_role_reads(self):
        r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo", "MichaelHeaton/nexus-sandbox",
                             "--skills-sha", "main")
        self.assertEqual(r.returncode, 0, r.stderr)
        args = self.claude_args()
        system = args[args.index("--append-system-prompt") + 1]
        role = (ROOT / "roles/coder.md").read_text()
        for rel in re.search(r"^reads: \[([^\]]*)\]$", role, re.M).group(1).split(","):
            with self.subTest(file=rel.strip()):
                self.assertEqual(system.count((ROOT / rel.strip()).read_text().strip()), 1)

    def test_a_listed_file_that_is_missing_stops_before_the_model_call(self):
        src = self.out / "skills-src"
        git("clone", "-q", str(self.origin / "MichaelHeaton" / "skills.git"), str(src))
        git("rm", "-q", "profiles/routines/coder.md", cwd=src)
        git("commit", "-qm", "drop the prompt", cwd=src)
        git("push", "-q", "origin", "HEAD:refs/heads/no-prompt-" + self.out.name, cwd=src)
        r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo", "MichaelHeaton/nexus-sandbox",
                             "--skills-sha", rev(src))
        self.assertEqual(r.returncode, 1)
        self.assertIn("lists profiles/routines/coder.md, which is not there", r.stderr)
        self.assertFalse(self.claude_called())

    # A missing or rejected key fails loudly and posts nothing.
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

    # Tokens in, tokens out and cost per run, in one fixed line the launcher reads.
    def test_usage_line_from_fixture_result(self):
        r = self.run_wrapper(*self.reviewer_args())
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [l for l in r.stdout.splitlines() if l.startswith("run-headless-role: usage ")]
        self.assertEqual(len(lines), 1, r.stdout)
        line = lines[0]
        self.assertRegex(line, r"^run-headless-role: usage run=\S+-EX-1632-pr-reviewer role=pr-reviewer "
                               r"ticket=EX-1632 pr=MichaelHeaton/homelab-infra#7 "
                               r"tokens_in=6000 tokens_out=950 cost_usd=0\.4213$")

    def test_usage_line_when_result_is_not_json(self):
        bad = self.out / "not-json.txt"
        bad.write_text("crashed\n")
        r = self.run_wrapper(*self.reviewer_args(), FAKE_RESULT=str(bad), FAKE_CODE="1")
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"run-headless-role: usage .* tokens_in=0 tokens_out=0 cost_usd=0\n")


# The API reviewer (direct mode with Iris and reviewer-post).
IRIS_TOKEN = "iris-tok-SECRET-4711"
POST_TOKEN = "post-tok-SECRET-0815"
API_TOOL_SET = {
    "role": "pr-reviewer",
    "allow": ["Read", "Glob", "Grep", "mcp__iris", "mcp__review__post_review"],
    "deny": ["Bash", "Write", "Edit"],
}
PR_BODY = "Fixes the thing.\r\n\r\nTicket: EX-1740  \n"
THREADS = {"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": [
    {"isResolved": False, "path": "a.sh", "line": 3, "comments": {"nodes": [
        {"databaseId": 901, "author": {"__typename": "Bot", "login": "michaelheaton-pr-reviewer"},
         "body": "🟡 Nit: quote it"},
        {"databaseId": 902, "author": {"__typename": "Bot", "login": "michaelheaton-coding-agents"},
         "body": "Fixed in this push"},
        {"databaseId": 903, "author": {"__typename": "User", "login": "MichaelHeaton"}, "body": "ok"},
        {"databaseId": 904, "author": None, "body": "from a deleted account"}]}},
]}}}}}


class FakeApi(http.server.BaseHTTPRequestHandler):
    """The GitHub API (one PR) and the n8n reviewer-post hook. Records every request."""
    state = {}

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _record(self, body=None):
        self.state["requests"].append({"method": self.command, "path": self.path,
                                       "auth": self.headers.get("Authorization"), "body": body})

    def do_GET(self):
        self._record()
        st, path = self.state, self.path.split("?")[0]
        if path == "/repos/MichaelHeaton/homelab-infra/pulls/7":
            return self._send(200, {"number": 7, "title": "t", "state": "open", "draft": False, "body": PR_BODY,
                                    "user": {"login": "michaelheaton-coding-agents[bot]"},
                                    "head": {"sha": st["head"]},
                                    "base": {"ref": "main", "repo": {"full_name": "MichaelHeaton/homelab-infra"}}})
        if path == "/repos/MichaelHeaton/homelab-infra/pulls/7/reviews":
            return self._send(200, [{"id": 1, "commit_id": st["head"], "state": "CHANGES_REQUESTED",
                                     "user": {"login": "michaelheaton-pr-reviewer[bot]"}}])
        if path == f"/repos/MichaelHeaton/homelab-infra/commits/{st['head']}/check-runs":
            return self._send(200, {"total_count": 1, "check_runs": [{"name": "static-checks",
                                                                       "conclusion": "success"}]})
        return self._send(404, {"message": "Not Found"})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        self._record(body)
        if self.path == "/graphql":
            return self._send(200, THREADS)
        if self.path == "/webhook/reviewer-post":
            # Echo the auth header back, so the test proves the tool redacts it before the model sees the answer.
            return self._send(self.state["post_code"], {"ok": True, "echo": self.headers.get("Authorization")})
        return self._send(404, {"message": "Not Found"})


@unittest.skipUnless(HAVE_TOOLS and HAVE_CURL, "needs bash, git, jq and curl")
class ApiReviewer(unittest.TestCase):
    _make_repo = HeadlessWrapper.__dict__["_make_repo"]
    run_wrapper = HeadlessWrapper.run_wrapper
    claude_args = HeadlessWrapper.claude_args
    claude_called = HeadlessWrapper.claude_called
    flag_values = HeadlessWrapper.flag_values

    @classmethod
    def setUpClass(cls):
        HeadlessWrapper.__dict__["setUpClass"].__func__(cls)
        cls.api_tool_set = cls.tmp / "tool-set-api.json"
        cls.api_tool_set.write_text(json.dumps(API_TOOL_SET))
        cls.post_token_file = cls.tmp / "post_token"
        cls.post_token_file.write_text(POST_TOKEN + "\n")
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        HeadlessWrapper.tearDownClass.__func__(cls)

    def setUp(self):
        HeadlessWrapper.setUp(self)
        FakeApi.state = {"requests": [], "head": self.pr_head, "post_code": 200}

    def api_env(self, **over):
        env = {"IRIS_MCP_URL": "http://iris-mcp.test:8080/mcp", "IRIS_TOKEN_CMD": f"echo {IRIS_TOKEN}",
               "REVIEW_POST_URL": f"{self.base}/webhook/reviewer-post",
               "REVIEW_POST_TOKEN_FILE": str(self.post_token_file), "GITHUB_API_URL": self.base}
        env.update(over)
        return env

    def api_args(self, *extra, tool_set=None):
        return ("--role", "pr-reviewer", "--repo", "MichaelHeaton/homelab-infra", "--pr", "7",
                "--tool-set", str(tool_set or self.api_tool_set), "--ticket", "EX-1740", "--skills-sha", "main",
                *extra)

    def mcp_session(self, *calls):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        for i, args in enumerate(calls):
            msgs.append({"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call",
                         "params": {"name": "post_review", "arguments": args}})
        f = self.out / "mcp-in"
        f.write_text("".join(json.dumps(m) + "\n" for m in msgs))
        return str(f)

    def mcp_replies(self):
        return {r["id"]: r for r in map(json.loads, (self.out / "mcp-out").read_text().splitlines())}

    def assert_no_secret(self, *texts):
        for t in texts:
            self.assertNotIn(IRIS_TOKEN, t)
            self.assertNotIn(POST_TOKEN, t)

    @staticmethod
    def prompt_tools():
        prompt = (ROOT / "profiles/routines/pr-reviewer.md").read_text()
        m = re.search(r"API runner:.*? Tools: ([^.]+)\.", prompt)
        assert m, "the reviewer prompt has no API runner Tools: line"
        return [t.strip() for t in m.group(1).split(",")]

    # The Iris server from IRIS_MCP_URL / IRIS_TOKEN_CMD, token never in the config or the prompt.
    def test_direct_mode_loads_iris_with_a_token_helper(self):
        r = self.run_wrapper(*self.api_args(), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        mcp = json.loads((self.out / "mcp.json").read_text())
        iris = mcp["mcpServers"]["iris"]
        self.assertEqual(iris["type"], "http")
        self.assertEqual(iris["url"], "http://iris-mcp.test:8080/mcp")
        self.assertNotIn("headers", iris)           # no static token: the helper runs on every (re)connect
        helper_out = json.loads((self.out / "helper-out").read_text())
        self.assertEqual(helper_out, {"Authorization": f"Bearer {IRIS_TOKEN}"})
        prompt = self.claude_args()[self.claude_args().index("-p") + 1]
        self.assertIn("Runner: API (direct mode)", prompt)
        self.assert_no_secret((self.out / "mcp.json").read_text(), prompt, r.stdout, r.stderr)
        self.assertIn("api-reviewer=on", r.stdout)

    def test_dry_run_shows_presence_not_values(self):
        r = self.run_wrapper(*self.api_args("--dry-run"), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("api reviewer: iris server present, post url present", r.stdout)
        for value in ("iris-mcp.test", "webhook/reviewer-post", IRIS_TOKEN, str(self.post_token_file)):
            self.assertNotIn(value, r.stdout + r.stderr)
        self.assertFalse(self.claude_called())
        r = self.run_wrapper(*self.reviewer_args("--dry-run"))
        self.assertIn("api reviewer: off", r.stdout)

    def test_failing_iris_token_cmd_stops_before_the_model_call(self):
        for cmd in ("exit 1", "true", "echo"):
            with self.subTest(cmd=cmd):
                r = self.run_wrapper(*self.api_args(), **self.api_env(IRIS_TOKEN_CMD=cmd))
                self.assertEqual(r.returncode, 1)
                self.assertIn("could not get an Iris token", r.stderr)
                self.assertIn("nothing started, nothing posted", r.stderr)
                self.assertFalse(self.claude_called())

    def test_partial_api_config_is_refused(self):
        r = self.run_wrapper(*self.api_args(), **self.api_env(REVIEW_POST_URL=None))
        self.assertEqual(r.returncode, 1)
        self.assertIn("missing: REVIEW_POST_URL", r.stderr)
        r = self.run_wrapper(*self.api_args(), **self.api_env(REVIEW_POST_TOKEN_FILE=str(self.tmp / "nope")))
        self.assertEqual(r.returncode, 1)
        self.assertIn("REVIEW_POST_TOKEN_FILE is missing", r.stderr)
        self.assertFalse(self.claude_called())

    def reviewer_args(self, *extra):
        return HeadlessWrapper.reviewer_args(self, *extra)

    # Posting through REVIEW_POST_URL with the token file; no GitHub write credential anywhere.
    def test_post_review_sends_the_payload_with_the_bearer_token(self):
        good = {"ticket": "EX-1740", "body": "**TL;DR:** fine.\n\nVerdict: ready to merge",
                "comments": [{"path": "a.sh", "line": 3, "body": "🟡 Nit"}], "resolve": [901],
                "repo": "MichaelHeaton/iris", "pr": 99, "commit": "0" * 40}     # the model cannot redirect the post
        bad = {"ticket": "lab-1", "body": "", "comments": "x", "resolve": ["901"]}
        r = self.run_wrapper(*self.api_args(), FAKE_MCP_IN=self.mcp_session(bad, good, good), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        replies = self.mcp_replies()
        self.assertEqual(replies[1]["result"]["serverInfo"]["name"], "review")
        self.assertEqual([t["name"] for t in replies[2]["result"]["tools"]], ["post_review"])
        self.assertTrue(replies[10]["result"]["isError"])
        self.assertIn("refused: give ticket", replies[10]["result"]["content"][0]["text"])
        self.assertFalse(replies[11]["result"]["isError"])
        self.assertIn("sent: reviewer-post answered HTTP 200", replies[11]["result"]["content"][0]["text"])
        self.assertIn("[redacted]", replies[11]["result"]["content"][0]["text"])
        self.assertTrue(replies[12]["result"]["isError"])                  # one post per run
        self.assertIn("already posted", replies[12]["result"]["content"][0]["text"])
        posts = [q for q in FakeApi.state["requests"] if q["path"] == "/webhook/reviewer-post"]
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0]["auth"], f"Bearer {POST_TOKEN}")
        self.assertEqual(json.loads(posts[0]["body"]), {
            "repo": "MichaelHeaton/homelab-infra", "pr": 7, "commit": self.pr_head, "ticket": "EX-1740",
            "body": good["body"], "comments": good["comments"], "resolve": [901]})
        prompt = self.claude_args()[self.claude_args().index("-p") + 1]
        self.assert_no_secret(prompt, r.stdout, r.stderr, (self.out / "mcp-out").read_text(),
                              (self.out / "mcp-err").read_text(), (self.out / "mcp.json").read_text())
        # GitHub is only read, with the one-repo read token; nothing is written to it.
        gh = [q for q in FakeApi.state["requests"] if q["path"] != "/webhook/reviewer-post"]
        self.assertTrue(gh)
        for q in gh:
            self.assertEqual(q["auth"], "Bearer token-for-MichaelHeaton/homelab-infra")
            self.assertTrue(q["method"] == "GET" or q["path"] == "/graphql")
        self.assertNotIn("mutation", next(q["body"] for q in gh if q["path"] == "/graphql"))
        self.assertIn("author{__typename login}", next(q["body"] for q in gh if q["path"] == "/graphql"))

    def test_post_failure_is_reported_not_hidden(self):
        FakeApi.state["post_code"] = 403
        good = {"ticket": "EX-1740", "body": "b", "comments": [], "resolve": []}
        r = self.run_wrapper(*self.api_args(), FAKE_MCP_IN=self.mcp_session(good, good), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        replies = self.mcp_replies()
        self.assertTrue(replies[10]["result"]["isError"])
        self.assertIn("not posted: reviewer-post answered HTTP 403", replies[10]["result"]["content"][0]["text"])
        self.assertNotIn("already posted", replies[11]["result"]["content"][0]["text"])   # a failed post may retry

    def test_pr_data_replaces_gh_api(self):
        r = self.run_wrapper(*self.api_args(), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        data = self.out / "pr-data"
        self.assertEqual(sorted(p.name for p in data.iterdir()),
                         ["check-runs.json", "pr.json", "review-threads.json", "reviews.json", "summary.json"])
        summary = json.loads((data / "summary.json").read_text())
        want = hashlib.sha256(PR_BODY.replace("\r\n", "\n").strip().encode()).hexdigest()[:16]
        self.assertEqual(summary["description_sha256_16"], want)
        self.assertEqual(summary["head_sha"], self.pr_head)
        self.assertEqual(json.loads((data / "reviews.json").read_text())[0]["commit_id"], self.pr_head)
        self.assertEqual(json.loads((data / "check-runs.json").read_text())[0]["name"], "static-checks")
        threads = json.loads((data / "review-threads.json").read_text())
        self.assertEqual(threads[0]["first_comment_id"], 901)
        # GraphQL's App login has no "[bot]"; the wrapper adds it so it matches REST and the prompt.
        self.assertEqual(threads[0]["author"], "michaelheaton-pr-reviewer[bot]")
        self.assertEqual([c["author"] for c in threads[0]["comments"]],
                         ["michaelheaton-pr-reviewer[bot]", "michaelheaton-coding-agents[bot]", "MichaelHeaton", None])
        self.assertFalse(threads[0]["resolved"])
        args = self.claude_args()
        self.assertTrue(any(a.endswith("/pr-data") for a in self.flag_values(args, "--add-dir")))

    def test_api_reviewer_gets_the_skills_clone_for_the_class_list(self):
        # The prompt classifies findings from roles/review-finding-classes.md in the skills clone.
        r = self.run_wrapper(*self.api_args(), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        args = self.claude_args()
        dirs = [args[i + 1] for i, a in enumerate(args) if a == "--add-dir"]
        skills_dir = next(d for d in dirs if d.endswith("/skills"))
        prompt = args[args.index("-p") + 1]
        self.assertIn(f"Skills clone (read only, the prompt's commit): {skills_dir}", prompt)

    def test_moved_head_in_the_api_skips_without_a_model_call(self):
        FakeApi.state["head"] = "f" * 40
        r = self.run_wrapper(*self.api_args(), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Skipped, nothing posted", r.stdout)
        self.assertFalse(self.claude_called())

    def test_unreadable_pr_data_stops_before_the_model_call(self):
        r = self.run_wrapper(*self.api_args(), **self.api_env(GITHUB_API_URL=f"{self.base}/nowhere"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("could not read MichaelHeaton/homelab-infra#7 data", r.stderr)
        self.assertFalse(self.claude_called())

    # Every tool the prompt uses is loaded in direct mode and allowed by the tool set.
    def test_prompt_tools_are_loaded_in_direct_mode(self):
        tools = self.prompt_tools()
        script = WRAPPER.read_text()
        listed = re.search(r'^REVIEWER_API_TOOLS="([^"]*)"', script, re.M).group(1).split()
        self.assertEqual(tools, listed)
        r = self.run_wrapper(*self.api_args(), FAKE_MCP_IN=self.mcp_session(), **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        servers = json.loads((self.out / "mcp.json").read_text())["mcpServers"]
        posted_tools = [t["name"] for t in self.mcp_replies()[2]["result"]["tools"]]
        args = self.claude_args()
        forced_off = self.flag_values(args, "--disallowedTools")
        for tool in tools:
            with self.subTest(tool=tool):
                self.assertNotIn(tool, forced_off)
                if tool.startswith("mcp__"):
                    _, server, name = tool.split("__", 2)
                    self.assertIn(server, servers)
                    if server == "review":
                        self.assertIn(name, posted_tools)
                else:
                    self.assertIn(tool, ("Read", "Glob", "Grep"))    # built-in, read only

    def test_tool_set_missing_a_prompt_tool_is_refused(self):
        for bad in ({**API_TOOL_SET, "allow": ["Read", "Glob", "Grep", "mcp__iris"]},
                    {**API_TOOL_SET, "deny": ["mcp__review__post_review"]},
                    TOOL_SET):
            with self.subTest(bad=bad):
                f = self.out / "bad-tools.json"
                f.write_text(json.dumps(bad))
                r = self.run_wrapper(*self.api_args(tool_set=f), **self.api_env())
                self.assertEqual(r.returncode, 2)
                self.assertIn("does not allow what the API reviewer's prompt uses", r.stderr)
                self.assertIn("mcp__review__post_review", r.stderr)
                self.assertFalse(self.claude_called())

    def test_coder_role_never_gets_the_api_servers(self):
        r = self.run_wrapper("--role", "coder", "--ticket", "DEMO-121", "--repo", "MichaelHeaton/nexus-sandbox",
                             "--skills-sha", "main", **self.api_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads((self.out / "mcp.json").read_text()), {"mcpServers": {}})


if __name__ == "__main__":
    unittest.main()
