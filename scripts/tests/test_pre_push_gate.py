"""Tests for scripts/pre_push_gate.py, each against a throwaway git repository built in the test.

Run: python3 -m unittest scripts.tests.test_pre_push_gate -v
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import pre_push_gate as gate  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull}
HAS_PRE_COMMIT = gate.pre_commit_command() is not None and "PRE_PUSH_GATE_PRE_COMMIT" not in os.environ


class Repo(unittest.TestCase):
    """A repository whose `main` stands in for origin/main and whose `pr` branch is the pull request."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.git("init", "-q", "-b", "main")
        self.write("app/server.py", "def serve():\n    return 1\n")
        self.write("README.md", "# demo\n")
        self.commit("base")
        self.git("checkout", "-qb", "pr")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.dir), *args], env=ENV, check=True, capture_output=True,
                              text=True).stdout.strip()

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def gate(self, *args, body=None):
        argv = ["--repo", str(self.dir), "--base", "main", *args]
        if body is not None:
            self.write(".git/body.md", body)
            argv += ["--body", str(self.dir / ".git" / "body.md")]
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.dict(os.environ, ENV):
            code = gate.main(argv)
        return code, out.getvalue()


class Lint(Repo):
    def config(self):
        self.write(".pre-commit-config.yaml", "repos:\n- repo: local\n  hooks:\n  - id: no-badword\n"
                   "    name: no badword\n    language: pygrep\n    entry: BADWORD\n")

    def test_runs_pre_commit_from_the_base_to_head(self):
        self.config()
        self.write("app/server.py", "def serve():\n    return 2\n")
        self.commit("pr")
        record = self.dir / ".git" / "argv"
        fake = self.dir / ".git" / "fake-pre-commit"
        fake.write_text(f"#!/bin/sh\necho \"$@\" > {record}\n", encoding="utf-8")
        fake.chmod(0o755)
        with mock.patch.dict(os.environ, {"PRE_PUSH_GATE_PRE_COMMIT": str(fake)}):
            code, out = self.gate()
        self.assertEqual(code, 0, out)
        self.assertEqual(record.read_text().split(), ["run", "--from-ref", "main", "--to-ref", "HEAD",
                                                       "--show-diff-on-failure"])
        self.assertTrue(out.startswith("pre-push gate: PASS (lint ok;"), out)

    def test_a_failing_pre_commit_fails_the_push_with_its_report(self):
        self.config()
        self.commit("pr")
        fake = self.dir / ".git" / "fake-pre-commit"
        fake.write_text("#!/bin/sh\necho 'app/old.py:1: BADWORD'\nexit 1\n", encoding="utf-8")
        fake.chmod(0o755)
        with mock.patch.dict(os.environ, {"PRE_PUSH_GATE_PRE_COMMIT": str(fake)}):
            code, out = self.gate()
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith("pre-push gate: FAIL (lint failed;"), out)
        self.assertIn("app/old.py:1: BADWORD", out)
        self.assertNotIn("pre-existing", out)

    @unittest.skipUnless(HAS_PRE_COMMIT, "pre-commit is not installed")
    def test_fails_on_an_old_hit_in_a_touched_file(self):
        self.config()
        self.write("app/old.py", "x = 'BADWORD'\ny = 1\n")
        self.write("app/untouched.py", "z = 'BADWORD'\n")
        self.git("checkout", "-q", "main")
        self.commit("old hits on main")
        self.git("checkout", "-q", "pr")
        self.git("merge", "-q", "main")
        self.write("app/old.py", "x = 'BADWORD'\ny = 2\n")
        self.commit("touch line 2 only")
        code, out = self.gate()
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith("pre-push gate: FAIL (lint failed;"), out)
        self.assertIn("app/old.py", out)
        self.assertNotIn("app/untouched.py", out)
        self.assertIn("old ones included", out)
        self.assertNotIn("pre-existing", out)

    def test_missing_pre_commit_fails_the_push(self):
        self.config()
        self.commit("pr")
        with mock.patch.object(gate, "pre_commit_command", return_value=None):
            code, out = self.gate()
        self.assertEqual(code, 1, out)
        self.assertIn("pre-commit is not installed", out)

    def test_no_config_skips_lint(self):
        self.write("app/server.py", "def serve():\n    return 2\n")
        self.commit("pr")
        code, out = self.gate()
        self.assertEqual(code, 0, out)
        self.assertIn("lint skipped (no .pre-commit-config.yaml)", out)


class Description(Repo):
    def setUp(self):
        super().setUp()
        self.write("app/server.py", "def serve():\n    return 2\n")
        self.write("tests/test_server.py", "def test_serve_returns_two():\n    pass\n")
        self.commit("pr")

    def test_names_only_files_and_tests_in_the_diff(self):
        code, out = self.gate(body="Changes `app/server.py` and adds `test_serve_returns_two` in "
                                   "[the test](tests/test_server.py).\n")
        self.assertEqual(code, 0, out)
        self.assertIn("description ok", out)

    def test_refuses_a_file_that_is_not_in_the_diff(self):
        code, out = self.gate(body="Changes `app/server.py` and `README.md`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`README.md`, which is not in the diff", out)

    def test_refuses_a_file_that_is_not_at_head(self):
        code, out = self.gate(body="Changes `app/client.py`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`app/client.py`, which is not at HEAD", out)

    def test_refuses_a_test_the_diff_does_not_add(self):
        code, out = self.gate(body="New test `test_serve_handles_errors`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("test `test_serve_handles_errors`, which the diff does not add", out)

    def test_references_section_and_code_blocks_are_not_checked(self):
        body = ("Changes `app/server.py`.\n\n```\n$ cat README.md\n`README.md`\n```\n\n"
                "## References\n\nReads `README.md`, unchanged.\n\n## Tests\n\n`test_serve_returns_two`\n")
        code, out = self.gate(body=body)
        self.assertEqual(code, 0, out)

    def test_a_section_after_references_is_checked_again(self):
        code, out = self.gate(body="## References\n\n`README.md`\n\n## Tests\n\n`test_missing_one`\n")
        self.assertEqual(code, 1, out)
        self.assertIn("test_missing_one", out)

    def test_refuses_no_doc_impact_when_docs_changed(self):
        self.write("docs/usage.md", "use it\n")
        self.commit("docs")
        code, out = self.gate(body="Changes `app/server.py`.\n\nNo doc impact: internal change.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`No doc impact:` but the diff changes docs: docs/usage.md", out)

    def test_allows_no_doc_impact_on_a_code_only_diff(self):
        code, out = self.gate(body="Changes `app/server.py`.\n\n**No doc impact:** internal change.\n")
        self.assertEqual(code, 0, out)


class ApiVersions(Repo):
    def setUp(self):
        super().setUp()
        self.write("api/openapi.yaml", "openapi: 3.1.0\ninfo:\n  title: demo\n  version: 1.4.0\n")
        self.write("service.yaml", "name: demo\nversion: 1.4.0\n")
        self.commit("pr")

    def test_matching_version_passes(self):
        code, out = self.gate(body="Bumps the API version from 1.3.0 to 1.4.0 in `api/openapi.yaml` and "
                                   "`service.yaml`.\n")
        self.assertEqual(code, 0, out)

    def test_refuses_a_version_that_does_not_match_head(self):
        code, out = self.gate(body="API version 1.5.0 in `api/openapi.yaml` and `service.yaml`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("API version 1.5.0", out)
        self.assertIn("api/openapi.yaml has 1.4.0", out)

    def test_refuses_the_old_version_after_a_fix_push_moved_it(self):
        self.write("api/openapi.yaml", "openapi: 3.1.0\ninfo:\n  title: demo\n  version: 1.5.0\n")
        self.write("service.yaml", "name: demo\nversion: 1.5.0\n")
        self.commit("fix push")
        code, out = self.gate(body="API version 1.4.0 in `api/openapi.yaml` and `service.yaml`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("api/openapi.yaml has 1.5.0", out)

    def test_each_spec_file_carries_its_own_version(self):
        self.write("service.yaml", "name: demo\nversion: 0.1.0\n")
        self.commit("deploy version")
        code, out = self.gate(body="API version 1.4.0 in `api/openapi.yaml`, service version 0.1.0 in "
                                   "`service.yaml`.\n")
        self.assertEqual(code, 0, out)


class ApiVersionsAcrossServices(Repo):
    """Two services at different versions, as in nexus; the PR bumps only tickets."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.git("init", "-q", "-b", "main")
        self.write("catalog/openapi.yaml", "info:\n  version: 1.11.0\n")
        self.write("catalog/service.yaml", "version: 0.1.0\n")
        self.write("tickets/openapi.yaml", "info:\n  version: 0.5.0\n")
        self.commit("base")
        self.git("checkout", "-qb", "pr")
        self.write("tickets/openapi.yaml", "info:\n  version: 0.6.0\n")
        self.commit("pr")

    def test_the_changed_services_version_passes(self):
        code, out = self.gate(body="Bumps the tickets API version to 0.6.0 in `tickets/openapi.yaml`.\n")
        self.assertEqual(code, 0, out)

    def test_refuses_a_version_no_changed_spec_file_has(self):
        code, out = self.gate(body="Bumps the tickets API version to 0.7.0 in `tickets/openapi.yaml`.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("tickets/openapi.yaml has 0.6.0", out)
        self.assertNotIn("catalog", out)

    def test_another_services_version_is_not_taken_for_this_one(self):
        code, out = self.gate(body="Bumps the tickets API version to 1.11.0 in `tickets/openapi.yaml`.\n")
        self.assertEqual(code, 1, out)

    def test_no_spec_file_in_the_diff_skips_the_check(self):
        self.git("checkout", "-q", "main")
        self.git("checkout", "-qb", "docs-only")
        self.write("README.md", "# demo\n")
        self.commit("docs")
        code, out = self.gate(body="Docs for pre-commit version 4.7.0.\n")
        self.assertEqual(code, 0, out)


class OldWording(Repo):
    """Each test changes a value in the pull request and leaves its old statement elsewhere at the head."""

    KEPT = "## Old wording kept on purpose\n\n- `{token}`: {reason}\n"

    def setUp(self):
        super().setUp()
        self.git("checkout", "-q", "main")
        self.write("app/config.py", "RETRY_LIMIT = 3\nSTATE_FILE = 'state/old_cache.json'\n"
                   "def load_settings():\n    return RETRY_LIMIT\n")
        self.write("docs/guide.md", "Call `load_settings` to read the retry_limit.\n"
                   "The timeout: 30 applies. Runs on the nightly-sweep trigger.\n"
                   "Specs live in specs/old-spec.yaml.\n")
        self.write("specs/old-spec.yaml", "name: demo\n")
        self.write("app/limits.py", "timeout: 30\n")
        self.write("docs/notes.md", "The cache sits at state/old_cache.json.\n")
        self.write(".github/workflows/ci.yml", "on:\n  nightly-sweep:\n")
        self.commit("more base")
        self.git("checkout", "-q", "pr")
        self.git("reset", "-q", "--hard", "main")

    def test_a_renamed_identifier_still_named_in_a_doc_is_listed_by_file_and_line(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("load_settings", "read_settings"))
        self.commit("rename")
        code, out = self.gate(body="Renames the loader.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`load_settings`", out)
        self.assertIn("docs/guide.md:1:", out)
        self.assertNotIn("app/config.py:3", out)
        self.assertIn("old wording failed", out.splitlines()[0])

    def test_a_changed_default_leaves_its_old_phrase_listed(self):
        self.write("app/limits.py", "timeout: 60\n")
        self.commit("raise")
        code, out = self.gate(body="Raises the timeout.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`timeout: 30`", out)
        self.assertIn("docs/guide.md:2:", out)

    def test_a_removed_trigger_still_named_elsewhere_is_listed(self):
        self.write(".github/workflows/ci.yml", "on:\n  push:\n")
        self.commit("drop trigger")
        code, out = self.gate(body="Drops the nightly trigger.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`nightly-sweep`", out)
        self.assertIn("docs/guide.md:2:", out)

    def test_a_moved_spec_leaves_its_old_path_listed(self):
        self.git("mv", "specs/old-spec.yaml", "specs/new-spec.yaml")
        self.commit("move spec")
        code, out = self.gate(body="Moves the spec.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`specs/old-spec.yaml`", out)
        self.assertIn("docs/guide.md:3:", out)

    def test_a_changed_quoted_string_is_listed(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("state/old_cache.json",
                                                                                      "state/cache.json"))
        self.commit("move the state file")
        code, out = self.gate(body="Moves the state file.\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`state/old_cache.json`", out)
        self.assertIn("docs/notes.md:1:", out)

    def start_from_base_with(self, text):
        self.git("checkout", "-q", "main")
        self.write("docs/guide.md", (self.dir / "docs/guide.md").read_text() + text)
        self.write("docs/extra.md", text)
        self.commit("base mentions")
        self.git("checkout", "-q", "pr")
        self.git("reset", "-q", "--hard", "main")

    def test_a_tracker_ref_or_date_on_a_removed_line_is_not_old_wording(self):
        self.start_from_base_with("See LAB-1468, `PRJ-67` and `SKILLS-72` on 2026-12-10.\n")
        self.write("docs/extra.md", "No refs now.\n")
        self.commit("remove refs")
        code, out = self.gate(body="Removes refs.\n")
        self.assertEqual(code, 0, out)

    def test_a_plain_method_call_or_heading_on_a_removed_line_is_not_old_wording(self):
        self.start_from_base_with("Uses self.assertEqual and `## Stops` here.\n")
        self.write("docs/extra.md", "Nothing.\n")
        self.commit("remove calls")
        code, out = self.gate(body="Removes calls.\n")
        self.assertEqual(code, 0, out)

    def test_fixing_every_hit_passes(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("load_settings", "read_settings"))
        self.write("docs/guide.md", (self.dir / "docs/guide.md").read_text().replace("load_settings",
                                                                                      "read_settings"))
        self.commit("rename everywhere")
        code, out = self.gate(body="Renames the loader.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("old wording ok", out.splitlines()[0])

    def test_a_token_that_is_still_in_the_new_text_is_not_old(self):
        self.write("docs/guide.md", (self.dir / "docs/guide.md").read_text().replace(
            "Call `load_settings` to read", "Call `load_settings` to load"))
        self.commit("reword")
        code, out = self.gate(body="Rewords the guide.\n")
        self.assertEqual(code, 0, out)

    def test_a_listed_hit_with_a_reason_is_allowed(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("load_settings", "read_settings"))
        self.commit("rename")
        body = "Renames the loader.\n\n" + self.KEPT.format(
            token="load_settings", reason="the guide describes the release that still ships the old name")
        code, out = self.gate(body=body)
        self.assertEqual(code, 0, out)

    def test_a_listed_hit_without_a_reason_is_refused(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("load_settings", "read_settings"))
        self.commit("rename")
        code, out = self.gate(body="Renames.\n\n## Old wording kept on purpose\n\n- `load_settings`\n")
        self.assertEqual(code, 1, out)
        self.assertIn("`load_settings`", out)

    def test_the_section_is_not_checked_as_a_description_of_the_diff(self):
        self.git("mv", "specs/old-spec.yaml", "specs/new-spec.yaml")
        self.write("docs/guide.md", (self.dir / "docs/guide.md").read_text())
        self.commit("move spec")
        body = "Moves `specs/new-spec.yaml`.\n\n" + self.KEPT.format(
            token="specs/old-spec.yaml", reason="the guide names the path of the previous release")
        code, out = self.gate(body=body)
        self.assertEqual(code, 0, out)

    def test_without_a_body_the_check_is_not_run(self):
        self.write("app/config.py", (self.dir / "app/config.py").read_text().replace("load_settings", "read_settings"))
        self.commit("rename")
        code, out = self.gate()
        self.assertEqual(code, 0, out)
        self.assertIn("old wording not checked (no --body)", out)

    def test_a_deleted_files_own_text_is_not_searched(self):
        self.git("rm", "-q", "specs/old-spec.yaml")
        self.commit("delete")
        code, out = self.gate(body="Deletes the spec.\n")
        self.assertEqual(code, 1, out)
        self.assertNotIn("`name: demo`", out)


class Merge(Repo):
    def setUp(self):
        super().setUp()
        self.write("app/server.py", "def serve():\n    return 2\n\n\ndef stop():\n    return 0\n")
        self.before = self.commit("pr edits")
        self.git("checkout", "-q", "main")
        self.write("app/server.py", "def serve():\n    return 3\n")
        self.write("app/other.py", "x = 1\n")
        self.commit("main moved")
        self.git("checkout", "-q", "pr")

    def merge(self, resolved):
        subprocess.run(["git", "-C", str(self.dir), "merge", "-q", "main"], env=ENV, capture_output=True)
        self.write("app/server.py", resolved)
        return self.commit("merge main")

    def test_refuses_a_push_behind_the_base(self):
        code, out = self.gate("--review-round")
        self.assertEqual(code, 1, out)
        self.assertIn("HEAD conflicts with main in app/server.py", out)

    def test_behind_ok_does_not_cover_a_conflict(self):
        code, out = self.gate("--review-round", "--behind-ok")
        self.assertEqual(code, 1, out)
        self.assertIn("HEAD conflicts with main in app/server.py", out)

    def test_conflict_resolved_to_mains_side_needs_accept_dropped(self):
        after = self.merge("def serve():\n    return 3\n\n\ndef stop():\n    return 0\n")
        code, out = self.gate("--review-round", "--before", self.before, "--after", after)
        self.assertEqual(code, 1, out)
        self.assertIn("dropped 1 line(s)", out)
        self.assertIn("return 2", out)
        code, out = self.gate("--review-round", "--before", self.before, "--after", after,
                              "--accept-dropped", "app/server.py")
        self.assertEqual(code, 0, out)
        self.assertIn("merge ok", out)

    def test_refuses_a_merge_that_dropped_the_prs_edits(self):
        after = self.merge("def serve():\n    return 3\n")
        code, out = self.gate("--review-round", "--before", self.before, "--after", after)
        self.assertEqual(code, 1, out)
        self.assertIn("the merge dropped", out)
        self.assertIn("def stop():", out)

    def test_merge_that_kept_every_edit_passes(self):
        after = self.merge("def serve():\n    return 2\n\n\ndef stop():\n    return 0\n")
        code, out = self.gate("--review-round", "--before", self.before, "--after", after)
        self.assertEqual(code, 0, out)
        self.assertIn("pre-push gate: PASS", out)


class Behind(Repo):
    """main moved in other files, an approved design doc among them, so the merge train can bring it in."""

    def setUp(self):
        super().setUp()
        self.git("checkout", "-q", "main")
        self.write("docs/design/store.md", "Status: approved\n\nThe limit is `forty_rows`.\n")
        self.commit("design doc")
        self.git("checkout", "-q", "-B", "pr")
        self.write("app/new.py", "def added():\n    return 1\n")
        self.commit("pr edits")
        self.git("checkout", "-q", "main")
        self.write("docs/design/store.md", "Status: approved\n\nThe limit is `sixty_rows`.\n")
        self.commit("main moved")
        self.git("checkout", "-q", "pr")

    def test_refused_without_the_flag(self):
        code, out = self.gate("--review-round")
        self.assertEqual(code, 1, out)
        self.assertIn("1 commit(s) behind main", out)
        self.assertIn("--behind-ok", out)
        self.assertIn("nit fix on an approved PR", out)

    def test_flag_passes_and_mains_change_is_not_read_as_the_prs(self):
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "ticket.json"
            saved.write_text(json.dumps(ticket()), encoding="utf-8")
            code, out = self.gate("--review-round", "--behind-ok", "--ticket", str(saved), "--run-id", "run-1",
                                  body="Adds `app/new.py`.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("merge ok", out)


class Arguments(Repo):
    def test_behind_ok_needs_review_round(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            gate.main(["--repo", str(self.dir), "--behind-ok"])
        self.assertEqual(raised.exception.code, 2)

    def test_before_needs_review_round(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            gate.main(["--repo", str(self.dir), "--before", "a", "--after", "b"])
        self.assertEqual(raised.exception.code, 2)

    def test_not_a_repository_is_an_error(self):
        with tempfile.TemporaryDirectory() as empty:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = gate.main(["--repo", empty, "--base", "main"])
        self.assertEqual(code, 2)
        self.assertTrue(out.getvalue().startswith("pre-push gate: ERROR"))


CLAIM = "claim: coder, run run-1, instructions: skills@abc"
EVIDENCE = "Criterion 1: `python3 -m unittest`\n```\nOK\n```"


def ticket(comments=(), **fields):
    base = {"ref": "T-1", "status": "in_progress", "owner": "Michael", "waiting": False, "wait_kind": None,
            "waits": [], "blocked_by": [], "lease": None,
            "criteria": [{"text": "c", "done": False, "verify": "run `python3 -m unittest`"}],
            "comments": [{"author": "iris-agent-coder", "body": CLAIM, "created_at": "t1"}, *comments]}
    base.update(fields)
    return {"ticket": base}


class TicketChecks(Repo):
    def run_ticket(self, data, body="Fix.\n", extra=()):
        self.runs = getattr(self, "runs", 0) + 1
        self.write("app/server.py", f"def serve():\n    return {self.runs + 1}\n")
        self.commit("change")
        self.write(".git/ticket.json", json.dumps(data))
        return self.gate("--ticket", str(self.dir / ".git" / "ticket.json"), "--run-id", "run-1", *extra, body=body)

    def test_clean_ticket_passes(self):
        code, out = self.run_ticket(ticket())
        self.assertEqual(code, 0, out)

    def test_hold_block_and_wait_refuse(self):
        for fields in ({"status": "backlog"}, {"blocked_by": ["T-2"]}, {"waiting": True, "wait_kind": "person"}):
            code, out = self.run_ticket(ticket(**fields))
            self.assertEqual(code, 1, fields)
            self.assertIn("ticket failed", out)

    def test_a_read_without_a_field_the_check_needs_refuses_and_names_it(self):
        for field in ("status", "blocked_by", "waits", "waiting", "lease"):
            data = ticket()
            del data["ticket"][field]
            code, out = self.run_ticket(data)
            self.assertEqual(code, 1, field)
            self.assertIn(f"T-1 has no `{field}` field", out)

    def test_empty_fields_mean_none_and_a_held_lease_allows(self):
        for fields in ({"status": None, "blocked_by": None, "waits": None, "waiting": None, "lease": None},
                       {"blocked_by": False, "waits": False, "waiting": False, "lease": False},
                       {"lease": {"holder": "iris-agent-coder", "run_id": "run-1"}}):
            code, out = self.run_ticket(ticket(**fields))
            self.assertEqual(code, 0, f"{fields}: {out}")

    def test_pr_open_read_with_automatic_pr_wait_allows(self):
        pr_open = {"status": "pr_open", "waiting": True, "waits": ["pr"], "wait_kind": None, "wait_note": None,
                   "pr_state": "open", "blocked_by": []}
        code, out = self.run_ticket(ticket(**pr_open))
        self.assertEqual(code, 0, out)

    def test_other_wait_beside_the_pr_wait_refuses(self):
        for fields in ({"waits": ["pr", "person"]}, {"waits": ["pr"], "wait_kind": "person"}):
            code, out = self.run_ticket(ticket(status="pr_open", waiting=True, **fields))
            self.assertEqual(code, 1, fields)
            self.assertIn("has a wait", out)

    def test_unanswered_owner_comment_refuses_and_answer_allows(self):
        owner = {"author": "Michael", "body": "hold this", "created_at": "t2"}
        code, out = self.run_ticket(ticket([owner]))
        self.assertEqual(code, 1)
        self.assertIn("owner comment", out)
        answer = {"author": "iris-agent-coder", "body": "> hold this\nack, following it", "created_at": "t3"}
        self.assertEqual(self.run_ticket(ticket([owner, answer]))[0], 0)

    def test_evidence_comment_does_not_answer_an_owner_hold(self):
        hold = {"author": "Michael", "body": "Hold this, do not push", "created_at": "t2"}
        evidence = {"author": "iris-agent-coder", "body": EVIDENCE, "created_at": "t3"}
        code, out = self.run_ticket(ticket([hold, evidence], criteria=self.criteria()))
        self.assertEqual(code, 1)
        self.assertIn("owner comment", out)
        quoted = {"author": "iris-agent-coder", "body": "> Hold this, do not push\nStopping.", "created_at": "t4"}
        self.assertEqual(self.run_ticket(ticket([hold, evidence, quoted], criteria=self.criteria()))[0], 0)

    def test_short_owner_direction_needs_a_quote_line(self):
        for word in ("Hold", "Stop"):
            direction = {"author": "Michael", "body": word, "created_at": "t2"}
            evidence = {"author": "iris-agent-coder", "body": EVIDENCE + "\nStopping rule not hit; threshold ok.",
                        "created_at": "t3"}
            code, out = self.run_ticket(ticket([direction, evidence], criteria=self.criteria()))
            self.assertEqual(code, 1, word)
            self.assertIn("owner comment", out)
            self.assertIn("quotes its first 40 characters", out)
            quoted = {"author": "iris-agent-coder", "body": f"> {word}\nAcknowledged, stopping.", "created_at": "t4"}
            self.assertEqual(self.run_ticket(ticket([direction, evidence, quoted], criteria=self.criteria()))[0], 0)

    def test_block_quote_of_multi_line_direction_answers(self):
        direction = {"author": "Michael", "body": "Please hold.\nI want to look at the role text first before you push.",
                     "created_at": "t2"}
        answer = {"author": "iris-agent-coder", "body": "> Please hold.\n> I want to look at the role text first "
                  "before you push.\nStopping.", "created_at": "t3"}
        self.assertEqual(self.run_ticket(ticket([direction, answer]))[0], 0)

    def test_owner_comment_before_claim_is_ignored(self):
        data = ticket()
        data["ticket"]["comments"].insert(0, {"author": "Michael", "body": "old", "created_at": "t0"})
        self.assertEqual(self.run_ticket(data)[0], 0)

    def test_missing_claim_comment_refuses(self):
        data = ticket()
        data["ticket"]["comments"] = []
        self.assertEqual(self.run_ticket(data)[0], 1)

    def criteria(self, done=True):
        return [{"text": "c", "done": done, "verify": "run `python3 -m unittest`"}]

    def test_ticked_criterion_without_evidence_refuses(self):
        code, out = self.run_ticket(ticket(criteria=self.criteria()))
        self.assertEqual(code, 1)
        self.assertIn("criterion 1 is ticked", out)

    def test_ticked_criterion_with_evidence_allows(self):
        comment = {"author": "iris-agent-coder", "body": EVIDENCE, "created_at": "t2"}
        self.assertEqual(self.run_ticket(ticket([comment], criteria=self.criteria()))[0], 0)

    def test_evidence_must_quote_verify_command_and_output(self):
        for text in ("Criterion 1: done", "Criterion 1: `python3 -m unittest` passed",
                     "Criterion 1: ```\nOK\n```", "```\nOK\n```\n`python3 -m unittest`\n```\nOK\n```"):
            comment = {"author": "iris-agent-coder", "body": text, "created_at": "t2"}
            self.assertEqual(self.run_ticket(ticket([comment], criteria=self.criteria()))[0], 1, text)

    def test_unticked_criterion_needs_no_evidence(self):
        self.assertEqual(self.run_ticket(ticket(criteria=self.criteria(False)))[0], 0)

    def test_bare_follow_up_refuses_and_ticketed_allows(self):
        code, out = self.run_ticket(ticket(), body="Fix.\nThe rest is a follow-up.\nDo it later.\n")
        self.assertEqual(code, 1)
        self.assertEqual(out.count("defers work"), 2)
        self.assertEqual(self.run_ticket(ticket(), body="Fix.\nThe rest is a follow-up in SKILLS-9.\n")[0], 0)

    def test_later_than_and_fenced_text_are_not_follow_ups(self):
        body = "Fix, no later than now.\n```\nfollow-up\n```\n"
        self.assertEqual(self.run_ticket(ticket(), body=body)[0], 0)

    def design(self, status):
        self.git("checkout", "-q", "main")
        self.write("docs/design/x.md", f"# x\n\nStatus: {status}\n")
        self.commit("design")
        self.git("checkout", "-q", "pr")
        self.git("merge", "-q", "--no-edit", "main")
        self.write("docs/design/x.md", f"# x\n\nStatus: {status}\n\nmore\n")

    def test_approved_design_change_needs_owner_sign_off(self):
        self.design("approved")
        code, out = self.run_ticket(ticket())
        self.assertEqual(code, 1)
        self.assertIn("approved design doc", out)
        agent = {"author": "iris-agent-coder", "body": "design sign-off: ok", "created_at": "t2"}
        self.assertEqual(self.run_ticket(ticket([agent]))[0], 1)
        for text in ("No sign-off yet: wait for me", "Not sure about the sign-off: approved later?"):
            negated = {"author": "Michael", "body": text, "created_at": "t3"}
            answer = {"author": "iris-agent-coder", "body": f"> {text}\nok", "created_at": "t4"}
            self.assertEqual(self.run_ticket(ticket([negated, answer]))[0], 1, text)
        owner = {"author": "Michael", "body": "Design sign-off: approved", "created_at": "t3"}
        answer = {"author": "iris-agent-coder", "body": "> Design sign-off: approved\nnoted", "created_at": "t4"}
        self.assertEqual(self.run_ticket(ticket([owner, answer]))[0], 0)

    def test_draft_design_change_needs_no_sign_off(self):
        self.design("draft")
        self.assertEqual(self.run_ticket(ticket())[0], 0)

    def test_run_id_needs_ticket(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            gate.main(["--repo", str(self.dir), "--run-id", "x"])


class Documented(unittest.TestCase):
    def test_readme_names_every_option(self):
        root = Path(__file__).resolve().parents[2]
        section = (root / "README.md").read_text().split("## Pre-push gate", 1)[1].split("\n## ", 1)[0]
        options = re.findall(r'add_argument\("(--[a-z-]+)"', (root / "scripts" / "pre_push_gate.py").read_text())
        self.assertIn("--behind-ok", options)
        self.assertEqual([o for o in options if not re.search(re.escape(o) + r"(?![a-z-])", section)], [])


if __name__ == "__main__":
    unittest.main()
