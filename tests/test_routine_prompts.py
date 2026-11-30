"""Guards for the coder and pr-reviewer prompts (LAB-1612). Run: python3 -m unittest discover -s tests -v

Each test names the stale or missing text it guards against; all fail on the files as they were before LAB-1612.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def routine_prompt(name):
    text = read(f"profiles/routines/{name}.md")
    match = re.search(r"```text\n(.*?)\n```", text, re.S)
    assert match, f"no fenced prompt in profiles/routines/{name}.md"
    return match.group(1)


CODER_ROUTINE = routine_prompt("coder")
REVIEWER_ROUTINE = routine_prompt("pr-reviewer")
CODER_ROLE = read("roles/coder.md")
REVIEWER_ROLE = read("roles/pr-reviewer.md")
MANAGED = read("profiles/managed-agents/agents/pr-reviewer.md")
RULES = read("rules/coordinator-agent-rules.md")
REVIEWER_FILES = {"routine": REVIEWER_ROUTINE, "role": REVIEWER_ROLE, "managed": MANAGED}


class CoderPrompts(unittest.TestCase):
    def test_workflow_files_are_not_a_reason_to_stop(self):
        # LAB-1588: Agent Author PR accepts .github/workflows.
        self.assertNotIn("It refuses .github/workflows", CODER_ROUTINE)
        self.assertNotIn("secrets, applies, workflow files", CODER_ROUTINE)
        self.assertIn("secrets, applies, UI clicks", CODER_ROUTINE)
        self.assertIn(".github/workflows", CODER_ROLE)
        self.assertIn("tier-3", CODER_ROUTINE)

    def test_fixes_prs_opened_by_michael_through_target_branch(self):
        # LAB-1658: fails on the prompts as they were, which fixed only PRs by the coding-agents App.
        self.assertIn("opened by `MichaelHeaton` or `michaelheaton-coding-agents[bot]`", CODER_ROUTINE)
        self.assertNotIn("open, by `michaelheaton-coding-agents[bot]`", CODER_ROUTINE)
        self.assertIn("target_branch=<the PR's head branch>", CODER_ROUTINE)
        self.assertIn("anyone else", CODER_ROUTINE)
        self.assertIn("target_branch", CODER_ROLE)

    def test_repo_list_includes_homelab_dispatch(self):
        self.assertIn("agentic-workspace, homelab-dispatch", CODER_ROUTINE)

    def test_repo_list_includes_nexus_infra_and_edge(self):
        # Michael on LAB-1612: the repo list is step 2's text, so nexus-infra and nexus-edge go in the source file.
        self.assertIn("homelab-dispatch, nexus-infra, nexus-edge", CODER_ROUTINE)

    def test_groomed_gate_states_why_it_holds(self):
        # Chesterton's fence both ways: the gate stays, with its reason next to the prompt.
        text = read("profiles/routines/coder.md")
        self.assertIn("groomed or in progress", CODER_ROUTINE)
        self.assertIn("LAB-1610", text)

    def test_resume_carries_on(self):
        for prompt in (CODER_ROUTINE, CODER_ROLE):
            self.assertIn("Resume", prompt)
            self.assertIn("Do not start over", prompt.replace("do not start over", "Do not start over"))

    def test_claim_comment_has_no_time(self):
        # LAB-1450: no dates or times in ticket comments.
        self.assertNotIn("run <time Mountain>", CODER_ROUTINE)

    def test_coder_role_is_patch_mode_not_draft(self):
        self.assertNotIn("draft pull request", CODER_ROLE)
        self.assertNotIn("scratch branch", CODER_ROLE)
        self.assertIn("patch mode", CODER_ROLE)


class ReviewerPrompts(unittest.TestCase):
    def test_no_stale_verdict_or_state_text(self):
        for name, text in REVIEWER_FILES.items():
            for stale in ("ready for Michael", "COMMENT review", "Blocking", "only comments", "You only comment"):
                self.assertNotIn(stale, text, f"{name} still says {stale!r}")

    def test_layout_and_verdict(self):
        for name, text in REVIEWER_FILES.items():
            for needed in ("TL;DR", "### Findings", "### Checks", "### Ticket", "Verdict: ready to merge",
                           "Verdict: changes needed"):
                self.assertIn(needed, text, f"{name} lacks {needed!r}")

    def test_state_follows_verdict(self):
        for name, text in REVIEWER_FILES.items():
            self.assertIn("LAB-1498", text, f"{name} does not say the verdict sets the review state")

    def test_severity_tags_come_from_review_md(self):
        for name, text in REVIEWER_FILES.items():
            self.assertIn("REVIEW.md", text)
            self.assertIn("Pre-existing", text, f"{name} lacks the iris tag set")

    def test_only_skip_is_same_head_and_description(self):
        self.assertIn("pr-description-sha256", REVIEWER_ROUTINE)
        self.assertNotIn("no review by `michaelheaton-pr-reviewer[bot]` exists at its current head", REVIEWER_ROUTINE)
        self.assertIn("Never skip a PR because of its state", REVIEWER_ROUTINE)

    def test_repo_list_matches_the_coder(self):
        # The reviewer must find agent PRs in every repo the coder can open them in.
        for name, text in (("routine", REVIEWER_ROUTINE), ("managed", MANAGED)):
            self.assertIn("homelab-dispatch, nexus-infra, nexus-edge", text, f"{name} repo list lacks the nexus repos")

    def test_coder_start_is_on_changes_needed(self):
        self.assertNotIn("after an Important finding", REVIEWER_ROUTINE)


class ChestertonsFence(unittest.TestCase):
    def test_in_both_prompts_and_the_shared_rules(self):
        for name, text in {"coder routine": CODER_ROUTINE, "coder role": CODER_ROLE, "reviewer routine": REVIEWER_ROUTINE,
                           "reviewer role": REVIEWER_ROLE, "managed": MANAGED, "rules": RULES}.items():
            self.assertIn("Chesterton", text, name)

    def test_reviewer_flags_unexplained_removal_as_important(self):
        for text in (REVIEWER_ROUTINE, REVIEWER_ROLE, MANAGED):
            self.assertRegex(text, r"no stated reason[^.]*Important|Important finding")

    def test_coder_asks_instead_of_removing(self):
        self.assertIn("do not remove it", CODER_ROUTINE)
        self.assertIn("do not remove it", CODER_ROLE)


class RoutineSources(unittest.TestCase):
    def test_no_paste_hand_step(self):
        # Michael on LAB-1612: no hand patches to the live routines; they get the repo version by a deploy (own ticket).
        sources = {
            "README": read("README.md"),
            "coder": read("profiles/routines/coder.md"),
            "pr-reviewer": read("profiles/routines/pr-reviewer.md"),
        }
        for name, text in sources.items():
            with self.subTest(name):
                self.assertNotIn("pastes", text)
                self.assertNotIn("hand step", text)
                self.assertIn("deployed from", text)


class InventoryAndWording(unittest.TestCase):
    def test_inventory_row_matches_the_rules_file(self):
        # Review nit on skills#44: the row said 13 rules, 2026-11-16 and flagged rule 4 as a scratch-branch push.
        row = next(l for l in read("docs/skills-inventory.md").splitlines() if l.startswith("| `rules/coordinator-agent-rules.md`"))
        self.assertIn("The 15 rules", row)
        self.assertIn("2026-11-28", row)
        self.assertNotIn("scratch-branch push", row)
        # Review nit on skills#44 at d7ecb1f: a file changed on 2026-11-28 is not "the oldest file in the repo".
        self.assertNotIn("oldest file", row)
        self.assertEqual(len(re.findall(r"^\d+\. \*\*", RULES, re.M)), 15)

    def test_reviewer_state_comes_from_the_verdict(self):
        # The old pinned wording ("approves", "approve") is kept in the prompts; the new rule is pinned here.
        self.assertIn("sets its state from your verdict line", MANAGED)
        self.assertIn("with its own access; its one write is\ndispatching PR Review Post", REVIEWER_ROLE)

    def test_fence_does_not_renumber_the_coder_steps(self):
        steps = re.findall(r"^(\d+)\. ", CODER_ROLE, re.M)
        self.assertEqual(steps, [str(n) for n in range(1, 11)])
        self.assertIn("Chesterton's fence", CODER_ROLE)


if __name__ == "__main__":
    unittest.main()
