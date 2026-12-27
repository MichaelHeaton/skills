"""Rules and roles name the current kill switch, use patch mode (no scratch-branch dispatch),
leave the claim comment to the agent, and carry rule 1 as a per-role trial period with a record of who finished it.
No role in the trial overrides rule 1, and the inventory row describes the current rule 1.
Run: python3 -m unittest scripts.tests.test_rules_roles_current -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "rules").glob("*.md")) + sorted((ROOT / "roles").glob("*.md"))
RULES = (ROOT / "rules" / "coordinator-agent-rules.md").read_text()
INVENTORY = (ROOT / "docs" / "inventory" / "skills-inventory.md").read_text()


def flat(text):
    return re.sub(r"\s+", " ", text)


def rule(n):
    return re.search(rf"^{n}\. (.*?)(?=^\d+\. |^## )", RULES, re.M | re.S).group(1)


class RulesAndRolesCurrent(unittest.TestCase):
    def test_no_old_kill_switch_or_scratch_branch(self):
        # The retired kill switch and scratch-branch dispatch no longer appear in rules/ and roles/.
        for path in FILES:
            text = flat(path.read_text())
            with self.subTest(file=path.name):
                self.assertNotIn("NEXUS-" + "1891", text)
                self.assertNotRegex(text, r"(?i)scratch[- ]branch")

    def test_kill_switch_check_exists(self):
        r2 = flat(rule(2))
        self.assertIn("coordinator-paused", r2)
        self.assertIn("kill-switch ticket", r2)
        self.assertIn("unreadable switch counts as on", r2)
        self.assertIn("docs/decisions/kill-switch.md", r2)

    def test_rule_1_is_a_trial_period_per_role_with_a_record(self):
        r1 = flat(rule(1))
        self.assertIn("trial period per role", r1)
        self.assertIn("two clean runs", r1)
        self.assertRegex(r1, r"\*\*Finished the trial\*\*.*`coder`: since 23 Nov 2026")
        self.assertIn("A new role starts in its trial", r1)
        # The gate is named once so the Go Tickets cutover changes one line.
        self.assertEqual(flat(RULES).count("**Approval gate:**"), 1)

    def test_roles_in_the_trial_do_not_override_rule_1(self):
        trial = re.search(r"\*\*In the trial:\*\*(.*?)(?=\n\d+\. )", RULES, re.S).group(1)
        for name in re.findall(r"`([a-z-]+)`", trial):
            path = ROOT / "roles" / f"{name}.md"
            if not path.exists():
                continue
            with self.subTest(role=name):
                self.assertNotIn("rule 1 (scope) is the one ticket you are given", flat(path.read_text()))

    def test_inventory_row_matches_rule_1(self):
        row = next(line for line in INVENTORY.splitlines() if line.startswith("| coordinator-agent-rules |"))
        count = len(re.findall(r"^\d+\. ", RULES, re.M))
        self.assertIn(f"The {count} rules", row)
        self.assertNotIn("pinned to DEMO space", row)
        self.assertIn("trial period per role", row)
        for name in ("coder", "groomer", "pr-reviewer"):
            line = next(line for line in INVENTORY.splitlines() if line.startswith(f"| {name} | role |"))
            with self.subTest(role=name):
                self.assertNotIn("Scheduled coordinator", line)

    def test_rule_4_covers_someone_elses_pr_behind_or_conflicted(self):
        r4 = flat(rule(4))
        self.assertIn("never merge the default branch into its branch yourself and never push a commit to it", r4)
        self.assertIn("`PUT /repos/{owner}/{repo}/pulls/{n}/update-branch`", r4)
        self.assertRegex(r4, r"Conflicts, or a pull request in a stacked-PR stack.*start the coder on the pull request"
                             r".*merge-main mode")
        self.assertIn("only commits by the App or the owner, so one commit pushed from a session locks the coder out", r4)

    def test_rule_4_keeps_dispatcher_agents_from_update_branch_and_starting_the_coder(self):
        r4 = flat(rule(4))
        self.assertRegex(r4, r"\*\*A dispatcher-started agent\*\* leaves that pull request alone, unless it is the "
                             r"coder started on that pull request as its item\. It does not call update-branch")
        self.assertIn("It does not start the coder either: agents never start other agents.", r4)
        self.assertRegex(r4, r"\*\*A chat session working the owner's pull request queue\*\*[^*]*update-branch[^*]*"
                             r"start the coder on the pull request")

    def test_rule_4_reads_out_of_date_like_the_coder(self):
        r4 = flat(rule(4))
        self.assertIn("When its `mergeable_state` is `behind`, leave it: the merge train updates", r4)
        self.assertIn("`mergeable_state` is `dirty`, or is not `behind` while", r4)
        self.assertIn("`behind_by` above 0", r4)
        self.assertIn("The train skips a pull request with auto-merge off", r4)
        self.assertRegex(r4, r"A `behind` pull request with auto-merge off is the one exception to leaving it: when "
                             r"it is approved and next to merge, call update-branch")
        self.assertIn("a null `mergeable` means GitHub is still computing it, so read it again after 10 seconds", r4)
        self.assertNotIn("(`mergeable` is true)", r4)

    def test_agent_writes_its_own_claim_comment(self):
        r12 = flat(rule(12))
        self.assertIn("you write the claim comment yourself", r12)
        self.assertNotIn("The coordinator writes the claim comment", r12)

    def test_coder_uses_patch_mode(self):
        files = [ROOT / "profiles/routines/coder.md", *sorted((ROOT / "roles/coder-reference").glob("*.md"))]
        text = flat("\n".join(p.read_text() for p in files))
        self.assertIn("patch mode", text)
        self.assertIn("replies.json", text)
        self.assertIn("INPUT_MERGE_MAIN", text)
        self.assertIn("Never resolve a thread", text)
        self.assertNotIn("Push the scratch branch", text)

    def test_pr_fixer_role_is_retired(self):
        self.assertNotIn("pr-fixer", RULES)


if __name__ == "__main__":
    unittest.main()
