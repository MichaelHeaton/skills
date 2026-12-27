"""Guards for the coder and pr-reviewer prompts. Run: python3 -m unittest discover -s tests -v

Each test names the stale or missing text it guards against; all fail on the files as they were before the prompts moved into profiles/routines/.
"""
import base64
import gzip
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# Any form of "paste" (any case) is a paste instruction, except the secrecy rule that forbids pasting a key.
PASTE_WORD = re.compile(r"(?i)\bpast(?:e|es|ed|ing)\b")
ALLOWED_PASTE = re.compile(r"(?i)never print, paste or commit a key")


def paste_instructions(text):
    """Every paste word in text outside the allowed secrecy rule, as a list (empty means clean)."""
    return PASTE_WORD.findall(ALLOWED_PASTE.sub("", text))


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def routine_prompt(name):
    text = read(f"profiles/routines/{name}.md")
    match = re.search(r"```text\n(.*?)\n```", text, re.S)
    assert match, f"no fenced prompt in profiles/routines/{name}.md"
    return match.group(1)


CODER_PROMPT = routine_prompt("coder")
# The files the prompt tells a run to read when their case comes up. A rule may live in the prompt or in one of them.
CODER_CASES = {name: read(f"roles/coder-reference/{name}.md")
               for name in ("open-pull-request", "merge-main", "unusual-patch")}
CODER_REASONS = read("docs/decisions/coder-routine.md")
CODER_ROUTINE = "\n".join([CODER_PROMPT, *CODER_CASES.values()])
REVIEWER_ROUTINE = routine_prompt("pr-reviewer")
CODER_ROLE = read("roles/coder.md")
REVIEWER_ROLE = read("roles/pr-reviewer.md")
MANAGED = read("profiles/managed-agents/agents/pr-reviewer.md")
RULES = read("rules/coordinator-agent-rules.md")
REVIEWER_FILES = {"routine": REVIEWER_ROUTINE, "role": REVIEWER_ROLE, "managed": MANAGED}


OPEN_PR = CODER_CASES["open-pull-request"]
MERGE_MAIN = CODER_CASES["merge-main"]


def section(text, heading):
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert match, f"no section {heading!r}"
    return re.sub(r"\s+", " ", match.group(1))


class CoderCases(unittest.TestCase):
    """A rule moved out of the prompt is only followed when the prompt says when to read its file."""

    def test_prompt_says_when_to_read_each_file(self):
        for name in CODER_CASES:
            with self.subTest(name):
                self.assertIn(f"{name}.md", CODER_PROMPT)
        self.assertIn("The reference files named below are in its roles/coder-reference/", CODER_PROMPT)
        self.assertIn("- A pull request: read open-pull-request.md", CODER_PROMPT)
        self.assertIn("If a PR is open, read open-pull-request.md", CODER_PROMPT)

    def test_every_run_rules_stay_in_the_prompt(self):
        # A run on a new ticket opens none of the files, so what every run needs may not move into one.
        for rule in ("never merge, never approve, never push to a default branch", "never resolve review threads",
                     "`auto-merge after CI and the reviewer pass`", "`owner's merge, because <reason>`", "`Could break:`",
                     "`Mitigated by:`", "`Person step:`", "scripts/pre_push_gate.py", "claim_lease", "extend_lease",
                     "Never stop holding a lease", "get_ticket LAB-1468", "Never end a run silently",
                     "Mitigate before you ship", "Chesterton's fence", "Hand step: <what> for <REF>",
                     "never retype it, rebuild it from memory or edit it", "`Tree check passed (<tree>)`"):
            with self.subTest(rule):
                self.assertIn(rule, CODER_PROMPT)

    def test_a_resumed_ticket_does_not_stop_at_nothing_to_do(self):
        work = section(OPEN_PR, "Is there work")
        self.assertIn("If none holds and the pull request is the payload, comment once on the ticket and stop", work)
        self.assertIn("its pull request having no work does not end the run", work)

    def test_each_file_says_when_it_applies(self):
        for name, text in CODER_CASES.items():
            with self.subTest(name):
                self.assertIn("Read this when", text.split("## ")[0])

    def test_step_numbers_the_files_use_exist(self):
        for name, text in CODER_CASES.items():
            for number in re.findall(r"\bstep (\d)", text):
                with self.subTest(name, step=number):
                    self.assertRegex(CODER_PROMPT, rf"(?m)^{number}\. ")


class CoderPrompts(unittest.TestCase):
    def test_workflow_files_are_not_a_reason_to_stop(self):
        # Agent Author PR accepts .github/workflows.
        self.assertNotIn("It refuses .github/workflows", CODER_ROUTINE)
        self.assertNotIn("secrets, applies, workflow files", CODER_ROUTINE)
        self.assertIn("secrets, applies, UI clicks", CODER_ROUTINE)
        self.assertIn(".github/workflows", CODER_ROUTINE)
        self.assertIn("tier-3", CODER_ROUTINE)

    def test_fixes_prs_opened_by_michael_through_target_branch(self):
        # Fails on the prompts as they were, which fixed only PRs by the coding-agents App.
        self.assertIn("opened by `MichaelHeaton` or `michaelheaton-coding-agents[bot]`", CODER_ROUTINE)
        self.assertNotIn("open, by `michaelheaton-coding-agents[bot]`", CODER_ROUTINE)
        self.assertIn("INPUT_TARGET_BRANCH=<the PR's head branch>", CODER_ROUTINE)
        self.assertIn("anyone else", CODER_ROUTINE)

    def test_coder_paths_use_the_items_own_owner(self):
        # A fixed MichaelHeaton owner in a repo path would read the wrong repository for a SpecterRealm item.
        for name, text in (("routine", CODER_ROUTINE), ("role", CODER_ROLE)):
            self.assertNotIn("MichaelHeaton/<repo>", text, f"{name} builds a path with a fixed owner")
        self.assertIn("<owner> and <repo> in every path and command are the item's own owner and name", CODER_ROUTINE)
        self.assertIn("gh api repos/<owner>/<repo>/pulls/<n>", CODER_ROUTINE)
        # A repo/<name> label or product carries no owner, so the prompt must say where a ticket's owner comes from.
        self.assertIn("for a ticket, from the owner/name in its PR link", CODER_ROUTINE)
        self.assertIn("the owner Agent Author PR's `repo` input description names", CODER_ROUTINE)

    def test_repo_scope_is_agent_author_prs_allowed_list(self):
        # No hard-coded repo list in step 2, so the prompt and Agent Author
        # PR's own list cannot drift.
        self.assertIn("any repository Agent Author PR allows (platform-bootstrap's managed list", CODER_ROUTINE)
        self.assertNotIn("agentic-workspace, homelab-dispatch", CODER_ROUTINE)

    def test_groomed_gate_states_why_it_holds(self):
        # Chesterton's fence both ways: the gate stays, with its reason in the decision record the prompt file names.
        text = CODER_REASONS
        self.assertIn("groomed or in progress", CODER_PROMPT)
        self.assertIn("the groomer exists to settle them first", re.sub(r"\s+", " ", text))

    def test_resume_carries_on(self):
        self.assertIn("Resume", CODER_ROUTINE)
        self.assertIn("Do not start over", CODER_ROUTINE)

    def test_claim_comment_has_no_time(self):
        # No dates or times in ticket comments.
        self.assertNotIn("run <time Mountain>", CODER_ROUTINE)

    def test_coder_is_patch_mode_not_draft(self):
        self.assertNotIn("draft pull request", CODER_ROLE)
        self.assertNotIn("scratch branch", CODER_ROLE)
        self.assertIn("patch mode", CODER_ROUTINE)


class ReviewerPrompts(unittest.TestCase):
    def test_no_stale_verdict_or_state_text(self):
        for name, text in REVIEWER_FILES.items():
            for stale in ("ready for Michael", "COMMENT review", "Blocking", "only comments", "You only comment"):
                self.assertNotIn(stale, text, f"{name} still says {stale!r}")

    def test_layout_and_verdict(self):
        # The role and the managed prompt link to roles/pr-review-layout.md instead of restating the layout.
        for name, text in REVIEWER_FILES.items():
            needed = ("Verdict: ready to merge", "Verdict: changes needed")
            if name == "routine":
                needed += ("TL;DR", "### Findings", "### Checks", "### Ticket")
            else:
                needed += ("pr-review-layout.md",)
            for item in needed:
                self.assertIn(item, text, f"{name} lacks {item!r}")

    def test_state_follows_verdict(self):
        for name, text in REVIEWER_FILES.items():
            flat = re.sub(r"\s+", " ", text).replace("`", "")
            self.assertRegex(flat, r"ready to merge.{0,40}approv", f"{name} does not say the verdict sets the review state")
            self.assertRegex(flat, r"changes needed.{0,40}request", f"{name} does not say changes needed requests changes")

    def test_severity_tags_come_from_review_md(self):
        for name, text in REVIEWER_FILES.items():
            self.assertIn("REVIEW.md", text)
            self.assertIn("Pre-existing", text, f"{name} lacks the iris tag set")

    def test_door_and_blast_radius_line(self):
        # Every review says how reversible the change is; an unmitigated one-way door is Important.
        for name, text in REVIEWER_FILES.items():
            text = re.sub(r"\s+", " ", text).replace("`", "")  # the role wraps lines and backticks names
            for item in ("**Door:** one-way|two-way (<how to undo>) · **Blast radius:**", "risk_recovery",
                         "auto_revert", "manual_fix", "backup_restore", "unrecoverable", "one-way door",
                         "Important finding", "REVIEW.md still wins where it says more"):
                self.assertIn(item, text, f"{name} lacks {item!r}")

    def test_only_skip_is_same_head_and_description(self):
        self.assertIn("pr-description-sha256", REVIEWER_ROUTINE)
        self.assertNotIn("no review by `michaelheaton-pr-reviewer[bot]` exists at its current head", REVIEWER_ROUTINE)
        self.assertIn("Never skip a PR because of its state", REVIEWER_ROUTINE)

    def test_repo_list_matches_the_coder(self):
        # The reviewer must find agent PRs in every repo the coder can open them in.
        for name, text in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            self.assertIn("MichaelHeaton/homelab-dispatch, MichaelHeaton/nexus-infra, MichaelHeaton/nexus-edge", text, f"{name} repo list lacks the nexus repos")

    def assert_gate(self, repo, *contexts):
        """The routine reads commit statuses for every repository, and lists the ones each of these repos must have."""
        text = re.sub(r"\s+", " ", REVIEWER_ROUTINE)
        self.assertIn("the commit statuses (gh api repos/<owner>/<repo>/commits/<sha>/status)", text)
        self.assertIn("so a missing status means the check did not pass", text)
        line = next(x for x in REVIEWER_ROUTINE.splitlines() if x.strip().startswith(f"- {repo}: "))
        for context in contexts:
            self.assertIn(f"`{context}`", line)
        return line

    def test_cp_verdant_is_reviewed(self):
        # cp-verdant's gates are Woodpecker commit statuses only (no check runs), so each prompt must read them.
        self.assert_gate("minecraft-modpack-cp-verdant", "ci/woodpecker/pr/pack-validate", "ci/woodpecker/pr/prettier")
        for name, prompt in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            self.assertIn("MichaelHeaton/my-workbench, MichaelHeaton/minecraft-modpack-cp-verdant", prompt,
                          f"{name} repo list lacks cp-verdant")
            if name == "routine":
                continue
            text = re.sub(r"\s+", " ", prompt).replace("`", "")
            self.assertIn("minecraft-modpack-cp-verdant: its gates are", text, f"{name} has no cp-verdant note")
            note = text[text.index("minecraft-modpack-cp-verdant: its gates are"):]
            note = note[:note.index(". ", note.index("context in Checks")) + 1]
            for item in ("ci/woodpecker/pr/pack-validate", "ci/woodpecker/pr/prettier", "commits/<sha>/status",
                         "context in Checks", "failing, pending or missing is a finding"):
                self.assertIn(item, note, f"{name}'s cp-verdant note lacks {item!r}")
        layout = re.sub(r"\s+", " ", read("roles/pr-review-layout.md")).replace("`", "")
        for item in ("ci/woodpecker/pr/pack-validate", "ci/woodpecker/pr/prettier"):
            self.assertIn(item, layout, f"layout lacks cp-verdant's {item!r}")

    def test_my_workbench_is_reviewed_with_its_own_gate(self):
        # my-workbench PRs are reviewed; its one gate is a Woodpecker status, not a check run.
        for name, text in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            self.assertIn("MichaelHeaton/harness-mods, MichaelHeaton/my-workbench", text,
                          f"{name} repo list lacks my-workbench")
        self.assertIn("agentic-workspace", REVIEWER_ROUTINE)  # kept while it is folded in
        for name, prompt in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            text = re.sub(r"\s+", " ", prompt).replace("`", "")
            for item in ("scripts/lint.sh", "ci/woodpecker/pr/checks", "commits/<sha>/status", "signed",
                         "commit.verification.verified", "my-workbench's AGENTS.md"):
                self.assertIn(item, text, f"{name}'s my-workbench note lacks {item!r}")
        layout = re.sub(r"\s+", " ", read("roles/pr-review-layout.md")).replace("`", "")
        self.assertIn("ci/woodpecker/pr/checks", layout)

    def test_skills_woodpecker_status_is_read(self):
        # skills reports its gates only as Woodpecker commit statuses, so the reviewer must read them.
        line = self.assert_gate("skills", "ci/woodpecker/pr/lint", "ci/woodpecker/pr/checks")
        for item in ("Pipeline is pending approval", "⚠️ waiting for approval (<status link>)", "not a finding"):
            self.assertIn(item, line)
        for name, prompt in (("managed", MANAGED),):
            text = re.sub(r"\s+", " ", prompt).replace("`", "")
            self.assertIn("skills: its gates are Woodpecker's lint and checks", text, f"{name} has no skills note")
            note = text[text.index("skills: its gates are Woodpecker's lint and checks"):]
            for item in ("ci/woodpecker/pr/lint", "ci/woodpecker/pr/checks", "commits/<sha>/status", "context in Checks"):
                self.assertIn(item, note, f"{name}'s skills note lacks {item!r}")
            # skills asks for approval on every pull request, so the status is usually pending approval when the
            # reviewer runs; that must not be a finding.
            note = note[:note.index(". ", note.index("context in Checks")) + 1]
            self.assertNotIn("failing, pending or missing is a finding", note, f"{name} flags pending approval")
            for item in ("Pipeline is pending approval", "⚠️ waiting for approval (<status link>)",
                         "not a finding"):
                self.assertIn(item, note, f"{name}'s skills note lacks {item!r}")
        layout = re.sub(r"\s+", " ", read("roles/pr-review-layout.md")).replace("`", "")
        self.assertIn("skills reports its gates only as the commit statuses ci/woodpecker/pr/lint and "
                      "ci/woodpecker/pr/checks", layout)
        self.assertIn("- ⚠️ ci/woodpecker/pr/checks: waiting for approval (<status link>)", layout)

    def test_packforge_is_reviewed_with_its_woodpecker_status(self):
        for name, prompt in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            text = re.sub(r"\s+", " ", prompt).replace("`", "")
            self.assertIn("minecraft-modpack-cp-verdant, SpecterRealm/minecraft-packforge", text,
                          f"{name} repo list lacks packforge")
            if name == "routine":
                self.assert_gate("SpecterRealm/minecraft-packforge", "ci/woodpecker/pr/checks")
                continue
            self.assertIn("SpecterRealm/minecraft-packforge: its gate is", text, f"{name} has no packforge note")
            note = text[text.index("SpecterRealm/minecraft-packforge: its gate is"):]
            note = note[:note.index(". ", note.index("context in Checks")) + 1]
            for item in ("ci/woodpecker/pr/checks", "commits/<sha>/status", "context in Checks",
                         "failing, pending or missing is a finding"):
                self.assertIn(item, note, f"{name}'s packforge note lacks {item!r}")

    def test_reviewer_paths_use_the_prs_own_owner(self):
        # A fixed MichaelHeaton owner in a repo path would read the wrong repository for a SpecterRealm PR.
        for name, text in REVIEWER_FILES.items():
            self.assertNotIn("MichaelHeaton/<repo>", text, f"{name} builds a path with a fixed owner")
            self.assertNotIn("(owner MichaelHeaton)", text, f"{name} still assumes owner MichaelHeaton")
        for name, text in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            self.assertIn("never a fixed owner", text, f"{name} does not say where <owner> comes from")
            self.assertIn("repos/<owner>/<repo>/", text)

    def test_coder_start_is_on_changes_needed(self):
        self.assertNotIn("after an Important finding", REVIEWER_ROUTINE)


class FindingClasses(unittest.TestCase):
    """The live reviewer prompt classifies every finding and counts it on its class ticket, by reference to the role
    file. Fails on the prompt as it was, which never named review-finding-classes."""

    def flat(self):
        return re.sub(r"\s+", " ", REVIEWER_ROUTINE)

    def filing(self):
        return re.sub(r"\s+", " ", read("roles/pr-reviewer-reference/finding-tickets.md"))

    def test_every_finding_gets_a_class_and_fix_at_from_the_class_list(self):
        text = self.flat()
        self.assertIn("Give every finding a class and a fix-at from roles/review-finding-classes.md", text)
        self.assertIn("then `[<class> / <fix-at>]`", text)
        self.assertTrue((ROOT / "roles" / "review-finding-classes.md").exists())

    def test_filing_steps_are_one_file_for_the_role_and_the_routine(self):
        text = self.flat()
        self.assertIn("follow roles/pr-reviewer-reference/finding-tickets.md before you post", text)
        self.assertIn("With no new finding, skip it", text)
        self.assertIn("never from memory or a copy", text)
        self.assertRegex(REVIEWER_ROLE, r"\n7\. Count each finding on its class ticket")
        self.assertIn("(pr-reviewer-reference/finding-tickets.md)", REVIEWER_ROLE)
        # The filing steps are not copied into the prompt, and a run does not need the long role file.
        self.assertNotIn("labels `review-finding-class`", text)
        self.assertNotIn("roles/pr-reviewer.md", text)

    def test_lookup_goes_through_the_named_report(self):
        self.assertIn("`review-finding-classes` (iris_tickets_shared_search_run)", self.flat())
        self.assertIn("only through the `review-finding-classes` report (`iris_tickets_shared_search_run`)", self.filing())
        self.assertIn("If you cannot file, put the unfiled class counts in the ticket comment", self.filing())

    def test_class_order_and_comment(self):
        text, filing = self.flat(), self.filing()
        self.assertLess(filing.index("## 1. Count it"), filing.index("## 2. Give it a prevention ticket"))
        self.assertIn("classes <class ticket refs counted on, or unfiled class counts>", text)
        self.assertIn("create nothing but class, prevention and lint-rule tickets", text)
        self.assertIn("fix-at `none` gets no class ticket and no prevention ticket", filing)

    def test_api_runner_classifies_and_files_nothing(self):
        # The API runner has the class list (the runner passes the skills clone) but no report or ticket create.
        text = self.flat()
        self.assertIn("still give every finding its class and fix-at, file no class, prevention or lint-rule ticket", text)
        self.assertNotIn("[class not read]", text)

    def test_each_thing_is_said_once(self):
        text = self.flat()
        self.assertIn("Say each thing once: the table names the finding, its line comment holds the reason and the fix (Details does, for a finding with no line in the diff)", text)
        self.assertIn("one sentence of at most 25 words", text)
        self.assertIn("one bullet for everything that passed", text)
        self.assertIn("Leave the whole block out when there is nothing", text)


class WoodpeckerStepLog(unittest.TestCase):
    """A failing Woodpecker check's log is read with woodpecker_step_log; GitHub Actions keeps --log-failed."""

    @staticmethod
    def flat(text):
        return re.sub(r"\s+", " ", text).replace("`", "")

    def test_coder_reads_woodpecker_logs_with_the_tool(self):
        for name, text in (("coder routine", CODER_ROUTINE),):
            text = self.flat(text)
            for item in ("woodpecker_step_log", "woodpecker.specterrealm.com", "the number at the end of the status link",
                         "failing step", "--log-failed"):
                self.assertIn(item, text, f"{name} lacks {item!r}")

    def test_coder_routine_names_the_tool_with_the_connector(self):
        iris_line = next(line for line in CODER_ROUTINE.splitlines() if line.startswith("Iris: use only"))
        self.assertIn("woodpecker_step_log", iris_line)

    def test_reviewer_reads_woodpecker_logs_on_homelab_daily(self):
        for name, text in (("reviewer routine", REVIEWER_ROUTINE), ("reviewer role", REVIEWER_ROLE)):
            text = self.flat(text)
            for item in ("woodpecker_step_log", "Homelab_daily", "woodpecker.specterrealm.com",
                         "the number at the end of the status link", "--log-failed", "log not read"):
                self.assertIn(item, text, f"{name} lacks {item!r}")


class ChestertonsFence(unittest.TestCase):
    def test_in_both_prompts_and_the_shared_rules(self):
        for name, text in {"coder routine": CODER_ROUTINE, "reviewer routine": REVIEWER_ROUTINE,
                           "reviewer role": REVIEWER_ROLE, "managed": MANAGED, "rules": RULES}.items():
            self.assertIn("Chesterton", text, name)

    def test_reviewer_flags_unexplained_removal_as_important(self):
        for text in (REVIEWER_ROUTINE, REVIEWER_ROLE, MANAGED):
            self.assertRegex(text, r"no stated reason[^.]*Important|Important finding")

    def test_coder_asks_instead_of_removing(self):
        self.assertIn("do not remove it", CODER_ROUTINE)
        # A role run hands the ticket back instead of asking through a wait.
        self.assertIn("A reason nobody can find for something you would remove is class `needs a decision`",
                      " ".join(CODER_ROLE.split()))


class RoutineSources(unittest.TestCase):
    def test_no_paste_hand_step(self):
        # No hand patches to the live routines; they get the repo version by a deploy.
        # The guard is on paste instructions, in any case. "Hand step ticket" is a ticket type, not a paste
        # instruction, so the routine may name it; the secrecy rule "never print, paste or commit a key" is allowed.
        sources = {
            "README": read("README.md"),
            "coder": read("profiles/routines/coder.md"),
            "pr-reviewer": read("profiles/routines/pr-reviewer.md"),
            "coder bootstrap": read("profiles/routines/coder.bootstrap.md"),
            "pr-reviewer bootstrap": read("profiles/routines/pr-reviewer.bootstrap.md"),
        }
        for name, text in sources.items():
            with self.subTest(name):
                self.assertEqual(paste_instructions(text), [])
                if "bootstrap" not in name:
                    self.assertIn("deployed from", text)

    def test_paste_guard_ignores_case_and_allows_hand_step_tickets(self):
        # skills#68 review, Nit 2: the old guard checked only the lowercase "hand step" and "pastes".
        self.assertNotEqual(paste_instructions("Paste this text into the routine."), [])
        self.assertNotEqual(paste_instructions("Michael PASTES step 6 by hand."), [])
        self.assertNotEqual(paste_instructions("Hand step: pasted into the task"), [])
        self.assertEqual(paste_instructions("Create a Hand step ticket and link it."), [])
        self.assertEqual(paste_instructions("Never print, paste or commit a key or token."), [])

    def test_role_files_are_not_called_the_routine_prompt(self):
        # The routine holds only its bootstrap, so no header may call a role file the routine's prompt.
        sources = {
            "README": read("README.md"),
            "coder": read("profiles/routines/coder.md"),
            "pr-reviewer": read("profiles/routines/pr-reviewer.md"),
        }
        for name, text in sources.items():
            with self.subTest(name):
                self.assertNotIn("is the prompt of the claude.ai routine", text)
                self.assertNotIn("exact prompt text of the claude.ai routines", text)
                self.assertIn("reads from `main`" if name != "README" else "read from `main`", text)


def bootstrap(name):
    text = read(f"profiles/routines/{name}.bootstrap.md")
    match = re.search(r"```text\n(.*?)\n```", text, re.S)
    assert match, f"no fenced bootstrap in profiles/routines/{name}.bootstrap.md"
    return text, match.group(1)


def front_matter(text):
    block = text.split("---", 2)[1]
    return dict(line.split(": ", 1) for line in block.strip().splitlines())


class Bootstraps(unittest.TestCase):
    """Each routine holds only a fixed bootstrap that reads its role file from main."""

    ROLES = {
        "coder": {"trigger": "trig_01NNSS8GV6PpXr9SLCXpmizv", "sections": (
            "Kill switch: get_ticket LAB-1468", "claim_lease", "Stopping rule")},
        "pr-reviewer": {"trigger": "trig_01GaPrcWLoE5eS8XFWuhPAVQ", "sections": (
            "Kill switch", "PR Review Post", "Verdict: ready to merge", "Verdict: changes needed")},
    }

    def test_role_files_exist_with_key_sections(self):
        for name, want in self.ROLES.items():
            prompt = routine_prompt(name)
            for needed in want["sections"]:
                with self.subTest(role=name, section=needed):
                    self.assertIn(needed, prompt)

    def test_bootstrap_path_is_a_real_role_file(self):
        for name in self.ROLES:
            with self.subTest(name):
                header, text = bootstrap(name)
                paths = set(re.findall(r"profiles/routines/[\w.-]+\.md", text))
                self.assertEqual(paths, {f"profiles/routines/{name}.md"})
                for rel in paths:
                    self.assertTrue((ROOT / rel).is_file(), rel)
                self.assertEqual(front_matter(header)["reads"], f"profiles/routines/{name}.md")

    def test_bootstrap_names_its_routine_and_is_replaced_whole(self):
        for name, want in self.ROLES.items():
            with self.subTest(name):
                header, _ = bootstrap(name)
                self.assertEqual(front_matter(header)["trigger_id"], want["trigger"])
                self.assertEqual(front_matter(read(f"profiles/routines/{name}.md"))["trigger_id"], want["trigger"])
                self.assertIn("only text in the claude.ai routine", header)
                self.assertIn("never edit it in place", header)

    def test_bootstrap_clones_main_and_records_the_sha(self):
        for name in self.ROLES:
            with self.subTest(name):
                _, text = bootstrap(name)
                self.assertIn("https://github.com/MichaelHeaton/skills at branch main", text)
                self.assertIn("`instructions: skills@<sha>`", text)
                self.assertIn("agents never start other agents", text)

    def test_role_files_record_the_sha(self):
        # Fails on the role files as they were: the claim and review comments named no instructions commit.
        self.assertIn("claim: coder, run <session id>, instructions: skills@<sha>", CODER_ROUTINE)
        self.assertRegex(REVIEWER_ROUTINE, r"`review: <repo>#<n> at <short sha>,[^`]*instructions: skills@<sha>`")


class KillSwitch(unittest.TestCase):
    """Both routines read the one kill-switch ticket (docs/decisions/kill-switch.md), so one label pauses the coder
    and the reviewer. Its id is a runtime identifier the prompts pass to Iris tools, so it is the one ticket id the
    routine files may carry."""

    KILL_SWITCH = "LAB-1468"

    def test_both_routines_read_the_same_switch(self):
        for name in ("coder", "pr-reviewer"):
            with self.subTest(name):
                step = next(l for l in routine_prompt(name).splitlines() if l.startswith("1. Kill switch:"))
                self.assertIn(self.KILL_SWITCH, step)
                self.assertEqual(set(re.findall(r"\b[A-Z]{2,}-\d+\b", step)), {self.KILL_SWITCH})

    def test_routine_files_carry_no_other_ticket_id(self):
        # The kill-switch id, the Iris project key the reviewer files prevention tickets under, and an example ref.
        allowed = {self.KILL_SWITCH, "PRJ-67", "ABC-123"}
        for path in sorted((ROOT / "profiles/routines").glob("*.md")):
            with self.subTest(path.name):
                found = set(re.findall(r"\b[A-Z]{2,}-\d+\b", path.read_text(encoding="utf-8")))
                self.assertLessEqual(found, allowed)

    def test_reviewer_stops_when_the_switch_is_unreadable(self):
        step = next(l for l in REVIEWER_ROUTINE.splitlines() if l.startswith("1. Kill switch:"))
        self.assertIn("If the call errors, stop", step)


class InventoryAndWording(unittest.TestCase):
    def test_inventory_row_matches_the_rules_file(self):
        # Review nit on skills#44: the row said 13 rules, 2026-11-16 and flagged rule 4 as a scratch-branch push.
        row = next(l for l in read("docs/skills-inventory.md").splitlines() if l.startswith("| `rules/coordinator-agent-rules.md`"))
        self.assertIn("The 15 rules", row)
        self.assertIn("2026-12-23", row)  # the date the rules file last changed
        self.assertNotIn("scratch-branch push", row)
        # Review nit on skills#44 at d7ecb1f: a file changed on 2026-11-28 is not "the oldest file in the repo".
        self.assertNotIn("oldest file", row)
        self.assertEqual(len(re.findall(r"^\d+\. \*\*", RULES, re.M)), 15)

    def test_reviewer_state_comes_from_the_verdict(self):
        # The old pinned wording ("approves", "approve") is kept in the prompts; the new rule is pinned here.
        self.assertIn("sets its state from your verdict line", MANAGED)
        self.assertIn("with its own access; its one write is\ndispatching PR Review Post", REVIEWER_ROLE)

    def test_fence_does_not_renumber_the_coder_steps(self):
        steps = re.findall(r"^(\d+)\. ", CODER_PROMPT, re.M)
        self.assertEqual(steps, [str(n) for n in range(1, 8)])
        self.assertIn("Chesterton's fence", CODER_PROMPT)


class CoderRolePointsToThePrompt(unittest.TestCase):
    """The role was a second long copy of the prompt, in other words, and the two drifted: the prompt learned to bring
    main into an open pull request and the role did not. The role now names the prompt and lists only its differences."""

    ROLE = " ".join(CODER_ROLE.split())

    def test_the_role_names_the_prompt_as_the_one_copy_and_says_which_wins(self):
        self.assertIn("Follow the prompt in [profiles/routines/coder.md](../profiles/routines/coder.md)", self.ROLE)
        self.assertIn("That prompt is the one copy of the steps", self.ROLE)
        self.assertIn("differs from the prompt or the rules, this file wins", self.ROLE)
        self.assertIn("lists only what differs", " ".join(read("profiles/routines/coder.md").split()))

    def test_the_role_lists_each_difference(self):
        for text in ("**Claim first.**", "**Then check, then move.**", "**Hand back, never a person wait.**",
                     "**You don't move the ticket to `pr_open`.**", "**The repository's `AGENTS.md`**"):
            self.assertIn(text, self.ROLE)

    def test_the_role_does_not_copy_the_steps(self):
        # Hand steps stays: rules/reason-classes.md sends other roles to it.
        role = re.sub(r"^## Hand steps\n.*?(?=^## )", "", CODER_ROLE, flags=re.S | re.M)

        def runs(text, n=15):
            words = re.findall(r"[a-z0-9_']+", text.lower())
            return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}

        self.assertEqual(sorted(runs(role) & runs(CODER_ROUTINE)), [])


class SelfReview(unittest.TestCase):
    """The coder reviews its own diff against the reviewer's standard before every Agent Author PR call."""

    def test_routine_self_reviews_before_dispatch(self):
        # Fails on the prompt as it was: step 5 went straight from the diff to the dispatch.
        review = CODER_ROUTINE.index("Review your own diff against the PR reviewer's standard")
        self.assertLess(review, CODER_ROUTINE.index("git diff --full-index origin/main HEAD"))
        self.assertLess(review, CODER_ROUTINE.index("Call ci_start_request"))
        self.assertIn("a new PR or a fix push", CODER_ROUTINE)

    def test_standard_is_referenced_not_copied(self):
        # By reference so the two cannot drift: name the reviewer's file and REVIEW.md, copy none of its checklist.
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                self.assertIn("profiles/routines/pr-reviewer.md", text)
                self.assertIn("REVIEW.md", text)
                self.assertNotIn("checked with skills/comment-check/SKILL.md in its PR-diff mode", text)
                self.assertNotIn("Run the tests for what changed if that takes under 10 minutes", text)
        self.assertIn("step 3 of profiles/routines/pr-reviewer.md", CODER_ROUTINE)
        self.assertRegex(REVIEWER_ROUTINE, r"\n3\. Review\.")

    def test_the_self_review_checklist(self):
        # skills#62 review: the role lacked the `No doc impact:` alternative, and the routine's inline
        # "(no hostnames, pins, ...)" read as "no pins"; the hard rules come from REVIEW.md by reference.
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = text.replace("\n   ", " ")
                self.assertIn("(or the body has a `No doc impact:` line)", flat)
                self.assertIn("the repository's hard rules hold as its REVIEW.md lists them", flat)
                self.assertNotIn("no hostnames, pins", flat)

    def test_comment_reports_findings_fixed(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                self.assertIn("`self-review: <N> findings fixed before push`", text.replace("\n   ", " "))


class MergeMain(unittest.TestCase):
    """A conflicted PR gets main through Agent Author PR merge-main mode, and no run ends
    silently."""

    def test_hard_rules_name_merge_main_mode(self):
        rules = next(l for l in CODER_ROUTINE.splitlines() if l.startswith("Hard rules:"))
        self.assertIn("merge-main mode", rules)
        self.assertIn("INPUT_MERGE_MAIN", rules)
        self.assertNotIn("ref main, patch mode)", rules)

    def test_pr_gate_lets_in_a_dirty_pr_and_leaves_behind_to_the_train(self):
        work = section(OPEN_PR, "Is there work")
        self.assertIn("`mergeable_state` is `dirty`", work)
        self.assertIn("A pull request that is only `behind` is the merge train's, not work for you", work)
        self.assertNotIn("`dirty` or `behind`", work)

    def test_exact_pipeline_variables(self):
        # The variables of the agent-author-pr Woodpecker pipeline, as the homelab-infra runbook lists them.
        for needed in ("`INPUT_TARGET_BRANCH=<head branch>`", "`INPUT_MERGE_MAIN=<head sha>`", "`INPUT_PATCH`",
                       "contents/docs/runbooks/agent-author-pr.md", "Merge main into an open PR"):
            self.assertIn(needed, CODER_ROUTINE)

    def test_both_cases(self):
        self.assertIn("send no patch", CODER_ROUTINE)
        self.assertIn('git diff --full-index "$HEAD_SHA" HEAD -- "${BOTH[@]}"', CODER_ROUTINE)
        self.assertIn("never as main's files in a normal patch", MERGE_MAIN)

    def test_merge_comes_before_the_review_fixes(self):
        self.assertIn("Main comes in before any fix", MERGE_MAIN)
        merge = OPEN_PR.index("## Before you fix anything")
        self.assertIn("[merge-main.md](merge-main.md)", section(OPEN_PR, "Before you fix anything"))
        self.assertLess(merge, OPEN_PR.index("## Fixing findings"))
        self.assertLess(merge, OPEN_PR.index("git diff --full-index <PR head sha> HEAD"))

    def test_no_silent_end(self):
        self.assertIn("Never end a run silently", CODER_ROUTINE)
        self.assertIn("coder: nothing to do on <repo>#<n>:", section(OPEN_PR, "Is there work"))


class RequiredContextsAndBehindBy(unittest.TestCase):
    """The coder said "nothing to do" on a PR 5 commits behind main whose one required status had never
    posted. Every test fails on the prompt as it was, which read only `mergeable_state` and never the required contexts."""

    def test_gate_reads_required_contexts_and_commit_statuses(self):
        step = section(OPEN_PR, "Read its state") + section(OPEN_PR, "Is there work")
        for needed in (".protection.required_status_checks.contexts[]", "rules/branches/<base>",
                       "required_status_checks", "commits/<sha>/check-runs", "commits/<sha>/status",
                       "A required context with neither a commit status nor a check run at the head", "It is work, not a pass",
                       "`agent-review`"):
            self.assertIn(needed, step)

    def test_staleness_comes_from_behind_by(self):
        self.assertIn("compare/<base>...<head sha> --jq .behind_by", section(OPEN_PR, "Read its state"))
        self.assertIn("`behind_by` is above 0 while the state is not `behind`", section(OPEN_PR, "Is there work"))
        self.assertIn("**`behind_by` above 0 with any other state:** yes", section(MERGE_MAIN, "Does main come in"))

    def test_behind_alone_never_merges_main_in(self):
        main_first = section(MERGE_MAIN, "Does main come in")
        self.assertIn("**`mergeable_state` is `behind`:** no.", main_first)
        for exception in ("a required context never posted at the head", "a cause main has already fixed"):
            self.assertIn(exception, main_first)
        self.assertIn("`--behind-ok` when that PR's `mergeable_state` is `behind`", CODER_ROUTINE)

    def test_coder_takes_the_stacked_behind_pr_that_sessions_send_it(self):
        # Rule 4 and the project template send this case to the coder, so the coder's prompt accepts it.
        self.assertIn("(in a stack, start the coder)", re.sub(r"\s+", " ", RULES))
        self.assertIn("(a PR in a stack: start the coder, as below)", read("profiles/claude-projects/_template.md"))
        work = section(OPEN_PR, "Is there work")
        self.assertIn("**`behind`, approved and in a stack.**", work)
        self.assertIn("repos/<owner>/<repo>/stacks?per_page=100", section(OPEN_PR, "Read its state"))
        self.assertIn("says `Verdict: ready to merge`", work)
        self.assertIn("it is approved and in a stack", section(MERGE_MAIN, "Does main come in"))
        clean = section(MERGE_MAIN, "Start it")
        self.assertIn("in a stack", clean)
        self.assertIn("a path changed on both sides", clean)

    def test_missing_context_after_merge_is_a_hand_step(self):
        line = section(MERGE_MAIN, "A required context that never posted")
        self.assertIn("ci_run_status", line)
        self.assertIn("Hand step ticket", line)
        self.assertIn("no empty commit", line)
        iris_line = next(l for l in CODER_ROUTINE.splitlines() if l.startswith("Iris: use only"))
        self.assertIn("ci_run_status", iris_line)

    def test_missing_context_wait_is_bounded(self):
        line = section(MERGE_MAIN, "A required context that never posted")
        self.assertNotIn("give it time", line)
        self.assertIn("once a minute for up to 10 minutes", line)

    def test_ci_run_status_missing_or_erroring_goes_to_a_hand_step(self):
        line = section(MERGE_MAIN, "A required context that never posted")
        self.assertIn("If `ci_run_status` is not on the connector or returns an error, do not retry it", line)
        self.assertIn("go straight to the Hand step ticket", line)
        self.assertLess(line.index("returns an error"), line.index("it is a Hand step ticket (step 6)"))
        self.assertIn("ci_run_status", CODER_REASONS)

    def test_comments_state_contexts_and_behind_by(self):
        self.assertIn("coder: nothing to do on <repo>#<n>: <mergeable_state>, behind_by <N>, required "
                      "<context>=<state at head> for each required context,", section(OPEN_PR, "Is there work"))
        self.assertIn("Add its `behind_by`, each required context with its state at head",
                      section(OPEN_PR, "In the step 6 comment"))

    def test_reason_is_recorded_next_to_the_prompt(self):
        header = re.sub(r"\s+", " ", CODER_REASONS)
        self.assertIn("behind_by", header)
        self.assertIn("the required contexts", header)


class AgentAuthorPrThroughWoodpecker(unittest.TestCase):
    """The coder starts Agent Author PR as the Woodpecker pipeline through ci_start_request, whose values travel in
    the call, so the patch is the printed file copied exactly. Fails on the prompts as they were, which dispatched the
    GitHub workflow agent-author-pr.yml with `-F patch=@patch.b64`; that workflow is disabled."""

    def test_no_github_dispatch_is_left(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                self.assertNotIn("gh workflow run agent-author-pr.yml", text)
                self.assertNotIn("patch=@patch.b64", text)
                self.assertNotIn("gh run watch", text)
                flat = " ".join(text.split())
                self.assertIn("ci_start_request", flat)
                self.assertIn("is no fallback", flat)

    def test_run_is_read_back_and_its_tree_compared(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = " ".join(text.split())
                self.assertIn("ci_run_status", flat)
                self.assertIn("woodpecker_step_log", flat)
                self.assertIn("`Tree check passed (<tree>)`", flat)
                self.assertIn("git rev-parse HEAD^{tree}", flat)
                self.assertIn("`REFUSED:`", flat)
                self.assertIn("may be yours", flat)

    def test_patch_is_copied_exactly_and_plain_diff_is_named(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = " ".join(text.split())
                self.assertIn("never retype it, rebuild it from memory or edit it", flat)
                self.assertIn("starting with `diff --git`", flat)
                self.assertIn("make_agent_patch.py", flat)
                self.assertIn("--plain` in homelab-infra", flat)
                self.assertIn("`${CI_...}`", flat)
                self.assertEqual(paste_instructions(text), [])

    def test_patch_is_built_as_before(self):
        self.assertIn("git diff --full-index origin/main HEAD | gzip -9 | base64 -w0 > patch.b64", CODER_ROUTINE)


class ConflictPatchRecipe(unittest.TestCase):
    """skills#67 review: the conflicted-case recipe ran `git diff ... -- $BOTH` unquoted and unchecked, so an empty
    list diffed every path (sending main's files) and a path with a space split. Runs the recipe from the prompt."""

    RECIPE = re.search(r"```bash\n(HEAD_SHA=\$\(git rev-parse HEAD\^1\);.*?> patch\.b64)\n```", CODER_ROUTINE, re.S).group(1)
    ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull}

    def git(self, repo, *args, check=True):
        return subprocess.run(["git", "-C", repo, *args], env=self.ENV, check=check, capture_output=True, text=True)

    def write(self, repo, name, text):
        Path(repo, name).write_text(text, encoding="utf-8")

    def merged_repo(self, repo, conflict, name="a b.txt", main_only="main-only.txt"):
        self.git(repo, "init", "-q", "-b", "main")
        self.write(repo, name, "base\n")
        self.write(repo, "other.txt", "base\n")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "base")
        self.git(repo, "checkout", "-qb", "pr")
        self.write(repo, name if conflict else "other.txt", "pr\n")
        self.git(repo, "commit", "-qam", "pr")
        self.git(repo, "checkout", "-q", "main")
        self.write(repo, name, "main\n")
        self.write(repo, main_only, "main\n")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "main moved")
        self.git(repo, "checkout", "-q", "pr")
        self.git(repo, "merge", "-q", "main", check=False)
        if conflict:
            self.write(repo, name, "main\npr\n")
            self.git(repo, "add", name)
            self.git(repo, "commit", "-q", "--no-edit")

    def run_recipe(self, repo, before=""):
        return subprocess.run(["bash", "-c", before + self.RECIPE], cwd=repo, env=self.ENV, capture_output=True, text=True)

    def test_sends_only_the_path_both_sides_changed(self):
        with tempfile.TemporaryDirectory() as repo:
            self.merged_repo(repo, conflict=True)
            run = self.run_recipe(repo)
            self.assertEqual(run.returncode, 0, run.stderr)
            patch = gzip.decompress(base64.b64decode(Path(repo, "patch.b64").read_text())).decode()
            self.assertIn("a/a b.txt", patch)
            self.assertNotIn("main-only.txt", patch)

    def test_keeps_an_unusual_name_whole(self):
        for name in ("new\nline.txt", "é ü.txt", "a]$(b).txt"):
            with self.subTest(name), tempfile.TemporaryDirectory() as repo:
                self.merged_repo(repo, conflict=True, name=name)
                run = self.run_recipe(repo)
                self.assertEqual(run.returncode, 0, run.stderr)
                patch = gzip.decompress(base64.b64decode(Path(repo, "patch.b64").read_text())).decode()
                self.assertEqual(patch.count("diff --git"), 1)
                self.assertIn("+main", patch)

    def test_sends_only_the_shared_path_without_bash_4(self):
        no_bash_4 = "enable -n mapfile readarray; declare() { return 2; }; "
        with tempfile.TemporaryDirectory() as repo:
            self.merged_repo(repo, conflict=True, name="Makefile", main_only="NOTICE")
            run = self.run_recipe(repo, before=no_bash_4)
            self.assertEqual(run.returncode, 0, run.stderr)
            patch = gzip.decompress(base64.b64decode(Path(repo, "patch.b64").read_text())).decode()
            self.assertEqual(patch.count("diff --git"), 1)
            self.assertIn("a/Makefile", patch)
            self.assertNotIn("NOTICE", patch)

    def test_uses_no_flag_macos_lacks(self):
        self.assertNotRegex(self.RECIPE, r"\b(comm|uniq)\b[^|;)]* -\w*z")

    def test_stops_when_no_path_was_changed_on_both_sides(self):
        with tempfile.TemporaryDirectory() as repo:
            self.merged_repo(repo, conflict=False)
            run = self.run_recipe(repo)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("no path changed on both sides", run.stderr)
            self.assertFalse(Path(repo, "patch.b64").exists())
        self.assertIn("If it prints `no path changed on both sides`", CODER_ROUTINE)


class PrePushGate(unittest.TestCase):
    """The coder runs scripts/pre_push_gate.py before every Agent Author PR call and quotes its first line. Every
    test fails on the prompts as they were, which ran `pre-commit run --files` on a hand-picked list and named no
    gate."""

    def test_gate_runs_before_every_patch_and_dispatch(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = " ".join(text.split())
                gate = flat.index("scripts/pre_push_gate.py --repo . --base origin/<base>")
                self.assertLess(gate, flat.index("git diff --full-index origin/main HEAD | gzip -9"))
                self.assertIn("--review-round", flat)
                self.assertIn("pre-commit run --from-ref origin/<base> --to-ref HEAD", flat)
                self.assertIn("`pre-push gate: PASS (...)`", flat)
        self.assertLess(CODER_ROUTINE.index("pre_push_gate.py"),
                        CODER_ROUTINE.index("Call ci_start_request"))

    def test_description_is_rebuilt_not_patched(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = " ".join(text.split())
                self.assertIn("never patched", flat)
                self.assertIn("`## References`", flat)

    def test_merge_main_is_checked_for_dropped_edits(self):
        self.assertIn("--review-round --before <old head sha> --after <new head sha>", CODER_ROUTINE)
        self.assertIn("--review-round --before HEAD^1 --after HEAD", CODER_ROUTINE)

    def test_evidence_comment_quotes_the_gate(self):
        step6 = re.search(r"\n6\. (.*?)\n7\. ", CODER_PROMPT, re.S).group(1)
        self.assertIn("the pre-push gate's first line", step6)

    def test_old_wording_step_is_documented_and_quoted(self):
        for name, text in (("routine", CODER_ROUTINE),):
            with self.subTest(name):
                flat = " ".join(text.split())
                self.assertIn("old wording of anything the diff removed or replaced", flat)
                self.assertIn("`## Old wording kept on purpose`", flat)
                self.assertIn("old-wording hits it printed", flat)

    def test_reason_is_recorded_next_to_the_prompt(self):
        header = " ".join(CODER_REASONS.split())
        self.assertIn("scripts/pre_push_gate.py", header)
        self.assertIn("a patch fires no git hook", header)


if __name__ == "__main__":
    unittest.main()
