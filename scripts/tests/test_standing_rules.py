"""rules/standing-rules.md: every line names what enforces it, local enforcers exist, no ticket refs, and the
coordinator rules point to it. Run: python3 -m unittest scripts.tests.test_standing_rules -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "standing-rules.md"
TICKET = re.compile(r"\b[A-Z][A-Z0-9]+-\d+\b")
NOT_TICKETS = re.compile(r"\b(UTF|SHA|CVE|ISO)-\d+\b")
LOCAL = ("skills/", "scripts/", "roles/", "rules/", "docs/", "profiles/")
# A cell that names one of these repos points at files there, not here, so its paths are not looked up locally.
OTHER_REPOS = re.compile(
    r"\b(homelab-infra|iris|nexus|platform-bootstrap|agent-terrarium|nexus-sandbox|agentic-workspace"
    r"|homelab-dispatch|nexus-infra|nexus-edge)\b"
)


def rows():
    out = []
    for line in RULES.read_text().splitlines():
        if line.startswith("| ") and not line.startswith("| Goal") and not line.startswith("| ---"):
            cells = [c.strip() for c in line.strip("|").split(" | ")]
            out.append(cells)
    return out


def local_enforcer_paths(cell):
    """Paths in this repo that an enforcer cell names: the first word of each backticked text
    (so `scripts/x.py --check` yields scripts/x.py). A cell that names another repo yields none."""
    if OTHER_REPOS.search(cell):
        return []
    words = (code.split()[0] for code in re.findall(r"`([^`]+)`", cell) if code.split())
    return [w for w in words if w.startswith(LOCAL)]


class StandingRules(unittest.TestCase):
    def test_has_rows(self):
        self.assertGreater(len(rows()), 0)

    def test_every_row_has_goal_why_and_enforcer(self):
        for cells in rows():
            self.assertEqual(len(cells), 3, cells)
            for c in cells:
                self.assertTrue(c, cells)

    def test_local_enforcers_exist(self):
        for cells in rows():
            for path in local_enforcer_paths(cells[2]):
                self.assertTrue((ROOT / path).exists(), f"{path} named as an enforcer does not exist")

    def test_enforcer_path_with_arguments_is_still_checked(self):
        self.assertEqual(local_enforcer_paths("`scripts/x.py --check` refuses it"), ["scripts/x.py"])

    def test_enforcer_cell_naming_another_repo_is_skipped(self):
        self.assertEqual(local_enforcer_paths("homelab-infra `scripts/make_agent_patch.py` refuses it"), [])

    def test_no_ticket_references_anywhere_in_rules(self):
        for path in sorted((ROOT / "rules").glob("*.md")):
            text = NOT_TICKETS.sub("", path.read_text())
            with self.subTest(file=path.name):
                self.assertEqual(TICKET.findall(text), [])

    def test_ticket_reference_pattern_catches_any_space(self):
        self.assertTrue(TICKET.search("see ABC-123"))
        self.assertIsNone(TICKET.search("plain text"))

    def test_decision_files_the_rules_point_to_exist(self):
        for name in ("kill-switch", "patch-mode-pull-requests", "review-findings-need-checks", "no-ticket-references"):
            self.assertTrue((ROOT / "docs" / "decisions" / f"{name}.md").exists(), name)

    def test_kill_switch_record_says_the_headless_runner_has_not_moved(self):
        text = " ".join((ROOT / "docs" / "decisions" / "kill-switch.md").read_text().split())
        self.assertIn("has not moved yet and still reads the previous switch ticket", text)
        self.assertNotIn("The dispatcher and the headless runner read the same label", text)

    def test_no_ticket_record_names_the_comment_hook(self):
        text = (ROOT / "docs" / "decisions" / "no-ticket-references.md").read_text()
        self.assertIn("no-tracker-ids-in-comments", text)
        self.assertIn("(tracker-ids-in-comments.md)", text)
        self.assertTrue((ROOT / "docs" / "decisions" / "tracker-ids-in-comments.md").exists())

    def test_no_ticket_rule_points_to_its_decision(self):
        self.assertIn("docs/decisions/no-ticket-references.md", RULES.read_text().replace("../", ""))

    def test_coordinator_rules_point_here(self):
        self.assertIn("standing-rules.md", (ROOT / "rules" / "coordinator-agent-rules.md").read_text())


if __name__ == "__main__":
    unittest.main()
