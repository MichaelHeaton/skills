"""Tests for scripts/claude_projects.py. Each known-bad case starts from the real profiles, breaks one
thing, and must fail the lint with the matching message (a check that cannot fail proves nothing).
Run: python3 -m unittest scripts.tests.test_claude_projects -v
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import claude_projects as cp  # noqa: E402

REAL = ROOT / "profiles" / "claude-projects"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(REAL.parent, self.tmp / "profiles")
        self.dir = self.tmp / "profiles" / "claude-projects"
        self.envdir = self.tmp / "profiles" / "cloud-environments"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, old, new):
        p = self.dir / name
        t = p.read_text(encoding="utf-8")
        self.assertIn(old, t, "test setup: text to break not found")
        p.write_text(t.replace(old, new, 1), encoding="utf-8")

    def editenv(self, name, old, new):
        p = self.envdir / name
        s = p.read_text(encoding="utf-8")
        self.assertIn(old, s, "test setup: text to break not found")
        p.write_text(s.replace(old, new, 1), encoding="utf-8")

    def assertFails(self, needle):
        probs = cp.lint(self.dir)
        self.assertTrue(any(needle in p for p in probs), f"expected {needle!r} in {probs}")


class RealFiles(Base):
    def test_real_profiles_pass(self):
        self.assertEqual(cp.lint(REAL), [])

    def test_cli_exit_codes(self):
        run = lambda d: subprocess.run([sys.executable, str(ROOT / "scripts/claude_projects.py"), "lint", "--dir", str(d)],
                                       capture_output=True, text=True)
        self.assertEqual(run(REAL).returncode, 0)
        self.edit("skills.md", "colour: purple", "colour: ")
        r = run(self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL", r.stdout)

    def test_expected_projects_exist_and_dropped_one_does_not(self):
        for slug in ["homelab-agent-ops", "nexus", "skills", "agent-terrarium", "colony-protocol",
                     "flyers-cycling-club", "ride-cedar-valley"]:
            self.assertTrue((REAL / f"{slug}.md").exists(), slug)
        self.assertFalse((REAL / "homelab-infra.md").exists())

    def test_every_project_has_approved_icon(self):
        for p in REAL.glob("*.md"):
            if p.name.startswith("_"):
                continue
            meta, _ = cp.parse(p.read_text(encoding="utf-8"))
            self.assertEqual(meta["icon_status"], "approved", p.name)


class KnownBad(Base):
    def test_missing_required_field(self):
        self.edit("skills.md", "environment: Home\n", "")
        self.assertFails("skills.md: missing field environment")

    def test_empty_list(self):
        self.edit("flyers-cycling-club.md", "iris_spaces:\n  - FLYERS\n", "iris_spaces:\n")
        self.assertFails("flyers-cycling-club.md: missing or empty list iris_spaces")

    def test_template_drops_test_per_finding_rule(self):
        self.edit("_template.md", "fails on the old code", "is written")
        self.assertFails("_template.md: missing rule: test-per-finding rule")
        self.assertFails("skills.md: rendered instructions miss rule: test-per-finding rule")

    def test_club_template_drops_test_per_finding_rule(self):
        self.edit("_template-club.md", "fails on the old code", "is written")
        self.assertFails("ride-cedar-valley.md: rendered instructions miss rule: test-per-finding rule")

    def test_template_sends_workflow_changes_as_a_patch_again(self):
        self.edit("_template.md", "A change to a workflow file (under .github/workflows/) goes through Agent Author PR in patch mode like any other change. Only a new",
                  "A change to a workflow or other executable file goes on the ticket as a tested, gzip-attached patch for Michael to apply. A new")
        self.assertFails("workflow file changes go through Agent Author PR")
        self.assertFails("stale rule: workflow changes sent as a patch for the owner")

    def test_template_drops_executable_patch_rule(self):
        self.edit("_template.md", "goes on the ticket as a tested, gzip-attached patch", "is handled somehow")
        self.assertFails("only executable changes go on the ticket as a patch")

    def test_template_drops_patch_mode(self):
        self.edit("_template.md", " in patch mode", "")
        self.assertFails("App PR rule")

    def test_template_lets_session_merge_main_into_someone_elses_pr(self):
        self.edit("_template.md", "never merge main into its branch here and never push to it",
                  "merge main into its branch and push it")
        self.assertFails("someone else's PR is brought up to date by the merge train, update-branch or the coder")

    def test_template_drops_update_branch_for_someone_elses_pr(self):
        self.edit("_template.md", "In any other state, `behind_by` above 0 with no conflicts: call GitHub's update-branch on it.", "")
        self.assertFails("someone else's PR is brought up to date by the merge train, update-branch or the coder")

    def test_template_drops_update_for_a_behind_pr_the_train_skips(self):
        self.edit("_template.md", "so when that one is approved and next to merge, call GitHub's update-branch on it",
                  "so it waits")
        self.assertFails("someone else's PR is brought up to date by the merge train, update-branch or the coder")

    def test_template_drops_coder_by_ref(self):
        self.edit("_template.md", "Tickets go to the coder by ref", "Give tickets to a sub-agent")
        self.assertFails("tickets go to the coder by ref")

    def test_club_template_drops_coder_by_ref(self):
        self.edit("_template-club.md", "Tickets go to the coder by ref", "Give tickets to a sub-agent")
        self.assertFails("tickets go to the coder by ref")

    def test_template_lets_session_take_a_lease(self):
        self.edit("_template.md", "Don't claim the ticket or take a lease in this session", "Take a lease")
        self.assertFails("session does not claim or lease the ticket")

    def test_club_template_lets_session_take_a_lease(self):
        self.edit("_template-club.md", "Don't claim the ticket or take a lease in this session", "Take a lease")
        self.assertFails("session does not claim or lease the ticket")

    def test_template_drops_source_of_truth(self):
        self.edit("_template.md", "The ticket is the one source of truth.", "Tickets are useful.")
        self.assertFails("ticket is the one source of truth")

    def test_template_drops_pr_review_post(self):
        self.edit("_template.md", "PR Review Post", "review tool")
        self.assertFails("PR Review Post reviewer rule")

    def test_ticket_link_rule_needs_slash_ref(self):
        self.edit("_template.md", "[[ tracker.ticket_url ]]/<REF>", "[[ tracker.ticket_url ]]")
        self.assertFails("ticket references are links")

    def test_unknown_placeholder(self):
        self.edit("_template.md", "Dates and times in Mountain.", "Dates in [[ project.timezone ]]. Mountain.")
        self.assertFails("unknown placeholder [[ project.timezone ]]")

    def test_duplicate_emoji_and_colour(self):
        self.edit("flyers-cycling-club.md", "display_name: \U0001f6b4", "display_name: \U0001f9f0")
        self.edit("flyers-cycling-club.md", "emoji: \U0001f6b4", "emoji: \U0001f9f0")
        self.edit("flyers-cycling-club.md", "colour: pink", "colour: purple")
        self.assertFails("already used")
        self.assertFails("colour purple already used")

    def test_display_name_without_emoji(self):
        self.edit("skills.md", "display_name: \U0001f9f0 Skills", "display_name: Skills")
        self.assertFails("display_name must start with the emoji")

    def test_colour_outside_palette(self):
        self.edit("skills.md", "colour: purple", "colour: mauve")
        self.assertFails("not one of")

    def test_blocked_term(self):
        self.edit("skills.md", "## Standing rules\n", "## Standing rules\n\n- Use the Plane board.\n")
        self.assertFails("blocked term")

    def test_aws_account_number_is_blocked_by_pattern(self):
        # Made-up account ID: the check must catch any 12-digit number, not one listed literal.
        self.edit("skills.md", "## Standing rules\n", "## Standing rules\n\n- Deploy to account 123456789012.\n")
        self.assertFails(r"blocked term /\b\d{12}\b/")

    def test_homelab_project_without_homelab_infra_repo(self):
        self.edit("skills.md", "  - MichaelHeaton/homelab-infra\n", "")
        self.assertFails("repos must include MichaelHeaton/homelab-infra")

    def test_club_instructions_leak_homelab_rules(self):
        self.edit("ride-cedar-valley.md", "member details stay out of public repos.",
                  "member details stay out of public repos. Dispatch the Agent Author PR workflow.")
        self.assertFails("club instructions mention homelab term 'Agent Author PR'")

    def test_club_without_workspace_suite(self):
        self.edit("flyers-cycling-club.md", "workspace_suite: google\n", "")
        self.assertFails("workspace_suite must be one of")

    def test_own_setup_project_leaks_homelab_rules(self):
        (self.dir / "own-example.md").write_text(
            (self.dir / "skills.md").read_text(encoding="utf-8")
            .replace("slug: skills", "slug: own-example").replace("template: _template.md", "template: own")
            .replace("\U0001f9f0", "\U0001f9ea").replace("colour: purple", "colour: yellow")
            + "\n## Project instructions\n\nDispatch the Agent Author PR workflow.\n", encoding="utf-8")
        self.assertFails("own-example.md: own-setup project mentions homelab term")

    def test_approved_with_open_values(self):
        self.edit("agent-terrarium.md", "status: draft", "status: approved")
        self.assertFails("approved but still has open values")

    def test_dropped_project_file_is_just_gone(self):
        # a leftover Homelab Infra file with a clashing emoji would be caught
        (self.dir / "homelab-infra.md").write_text((self.dir / "skills.md").read_text(encoding="utf-8")
                                                   .replace("slug: skills", "slug: homelab-infra"), encoding="utf-8")
        self.assertFails("already used")


class Environments(Base):
    def test_three_environments_exist(self):
        for slug in ["home", "flyers", "ride-cedar-valley"]:
            self.assertTrue((REAL.parent / "cloud-environments" / f"{slug}.md").exists(), slug)
        self.assertFalse((REAL.parent / "cloud-environments" / "terrarium-agent.md").exists())

    def test_project_environment_has_no_file(self):
        self.edit("skills.md", "environment: Home", "environment: Terrarium-Agent")
        self.assertFails("skills.md: environment 'Terrarium-Agent' has no file in cloud-environments")

    def test_environment_missing_loki_url(self):
        self.editenv("home.md", "  - LOKI_URL=[[ grafana.loki_url ]]\n", "")
        self.assertFails("home.md: missing telemetry setting LOKI_URL=[[ grafana.loki_url ]]")

    def test_environment_missing_loki_host(self):
        self.editenv("flyers.md", "  - LOKI_HOST=claude-flyers\n", "")
        self.assertFails("flyers.md: missing LOKI_HOST")

    def test_two_environments_cannot_share_a_label(self):
        self.editenv("flyers.md", "LOKI_HOST=claude-flyers", "LOKI_HOST=claude-cloud")
        self.assertFails("LOKI_HOST=claude-cloud is also used by")

    def test_otel_variable_is_refused(self):
        self.editenv("home.md", "  - LOKI_HOST=claude-cloud\n", "  - LOKI_HOST=claude-cloud\n  - OTEL_LOGS_EXPORTER=otlp\n")
        self.assertFails("OTEL_LOGS_EXPORTER is dropped before the session starts")

    def test_missing_setup_script(self):
        p = self.envdir / "home.md"
        t = p.read_text(encoding="utf-8")
        p.write_text("\n".join(l for l in t.split("\n") if not l.startswith("setup_script:")), encoding="utf-8")
        self.assertFails("home.md: missing field setup_script")

    def test_setup_script_must_be_a_reference(self):
        self.editenv("home.md", "setup_script: generated by make -s cloud-setup", "setup_script: #!/bin/bash cloud-setup")
        self.assertFails("setup_script must be a one-line reference")

    def test_telemetry_host_in_allowlist_is_refused(self):
        self.editenv("flyers.md", "  - none (package managers on)\n", "  - [[ grafana.otlp_host ]]\n")
        self.assertFails("telemetry host [[ grafana.otlp_host ]] is allowed by its network secret")

    def test_open_allowlist_is_refused(self):
        self.editenv("flyers.md", "  - none (package managers on)\n", "  - to-confirm\n")
        self.assertFails("allowlist must be the live list")

    def test_secret_must_say_basic_with_username(self):
        self.editenv("home.md", "a network secret of type Basic for the Loki host: username [[ grafana.loki_user ]], password the token",
                     "a bearer token for the Loki host")
        self.assertFails("secret loki_write must say 'type Basic'")

    def test_environment_missing_write_secret(self):
        self.editenv("ride-cedar-valley.md", "  - otlp_write |", "  - something_else |")
        self.assertFails("missing secret reference otlp_write")

    def test_secret_value_in_a_reference_is_refused(self):
        self.editenv("home.md", "source: [[ vault.terrarium_cloud_loki ]]", "source: glc_abcdefghijklmnop0123456789")
        self.assertFails("looks like it holds a secret value")

    def test_secret_value_in_env_var_is_refused(self):
        self.editenv("home.md", "  - LOKI_HOST=claude-cloud\n",
                     "  - LOKI_HOST=claude-cloud\n  - SOME_TOKEN=aB3dE6gH9jK2mN5pQ8sT1vW4yZ7cF0hJ3\n")
        self.assertFails("looks like it holds a secret value")

    def test_secret_without_mint_and_rotation_is_refused(self):
        self.editenv("home.md", " | minted in the Grafana Cloud access policies with the logs:write scope only, named for this environment", "")
        self.assertFails("secret needs 'name | what | mint | source: ... | rotation: ...'")

    def test_two_environments_cannot_share_a_token(self):
        self.editenv("flyers.md", "terrarium_flyers_loki_write", "terrarium_cloud_loki")
        self.assertFails("is also used by")

    def test_club_project_cannot_use_home(self):
        self.edit("flyers-cycling-club.md", "environment: Flyers", "environment: Home")
        self.assertFails("environment 'Home' does not list this project")
        self.editenv("home.md", "  - colony-protocol\n", "  - colony-protocol\n  - flyers-cycling-club\n")
        self.assertFails("mixes projects from different trust boundaries")

    def test_wrong_telemetry_label(self):
        self.edit("nexus.md", "telemetry_label: project=nexus", "telemetry_label: project=skills")
        self.assertFails("telemetry_label must be project=nexus")

    def test_environment_lists_project_that_uses_another(self):
        self.editenv("home.md", "  - colony-protocol\n", "  - colony-protocol\n  - flyers-cycling-club\n")
        self.assertFails("lists flyers-cycling-club but that project uses 'Flyers'")

    def test_missing_environments_folder(self):
        shutil.rmtree(self.envdir)
        self.assertFails("cloud-environments: folder missing")


class Render(Base):
    def test_render_fills_and_leaves_no_placeholder(self):
        for slug in ["skills", "flyers-cycling-club"]:
            meta, body = cp.parse((REAL / f"{slug}.md").read_text(encoding="utf-8"))
            out = cp.render_text(cp.template_text(REAL, meta["template"]), meta, cp.sections(body),
                                 "https://tracker.example/tickets/")
            self.assertNotIn("[[", out)
            self.assertIn("https://tracker.example/tickets/<REF>", out)
            self.assertNotIn("//<REF>", out.replace("https://", ""))

    def test_club_render_names_its_suite(self):
        meta, body = cp.parse((REAL / "ride-cedar-valley.md").read_text(encoding="utf-8"))
        out = cp.render_text(cp.template_text(REAL, meta["template"]), meta, cp.sections(body), "https://t.example/tickets")
        self.assertIn("office tools are m365", out)

    def test_club_template_says_suite_comes_from_the_project_file(self):
        # The prose must agree with PROJECT_KEYS: workspace.suite is a project-file key, never an answer-file key.
        text = (REAL / "_template-club.md").read_text(encoding="utf-8")
        self.assertIn("workspace.suite", cp.PROJECT_KEYS)
        self.assertNotRegex(text, r"answer-file key `workspace\.suite`")


if __name__ == "__main__":
    unittest.main()
