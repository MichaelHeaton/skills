"""SKILLS-77: one reason-class list, the Go Tickets spec's (nexus docs/design/tickets.md section 1.5) word for word.
The groomer and coder roles name only classes on it and never tell an agent to set a person wait.
Run: python3 -m unittest scripts.tests.test_reason_classes -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "rules" / "reason-classes.md"
ROLES = ["roles/groomer.md", "roles/coder.md"]
SPEC = ["more than one repo", "missing verify step", "needs a hand step", "needs a decision", "needs access",
        "too big", "wrong type", "wrong product", "blocked outside project", "stale grooming", "review findings",
        "QA gap", "build failed", "deploy failed", "validation failed", "other"]
# The wordings the roles used to tell an agent to set a person wait.
SET_WAIT = re.compile(r"(?i)\bset (a|one|the exact) (person )?wait|wait of kind `person`|wait_kind|set a wait on a person")


def flat(rel):
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def listed():
    section = RULES.read_text(encoding="utf-8").split("### Classes", 1)[1].split("###", 1)[0]
    return re.findall(r"^- `([^`]+)`: ", section, re.M)


class ReasonClassList(unittest.TestCase):
    def test_list_is_the_spec_list_once_each_in_order(self):
        self.assertEqual(listed(), SPEC)

    def test_needs_a_decision_is_in_the_rules_and_both_roles(self):
        self.assertIn("needs a decision", flat("rules/reason-classes.md"))
        for rel in ROLES:
            self.assertIn("class `needs a decision`", flat(rel), rel)

    def test_roles_name_only_listed_classes(self):
        for rel in ROLES:
            named = re.findall(r"\bclass `([^`]+)`", flat(rel))
            self.assertTrue(named, f"{rel} names no reason class")
            for name in named:
                self.assertIn(name, SPEC, f"{rel} names class {name!r}, which is not in rules/reason-classes.md")

    def test_roles_link_the_rules_file(self):
        for rel in ROLES:
            self.assertIn("../rules/reason-classes.md", flat(rel), rel)

    def test_a_repeated_class_gets_a_friction_note(self):
        self.assertIn("Friction: reason class <class> repeats (<project>)", flat("rules/reason-classes.md"))


class NoPersonWait(unittest.TestCase):
    def test_no_role_tells_an_agent_to_set_a_person_wait(self):
        for rel in ROLES:
            for sentence in re.split(r"(?<=[.;])\s", flat(rel)):
                if SET_WAIT.search(sentence):
                    self.assertRegex(sentence, r"(?i)\bnever\b|must not allow", f"{rel}: {sentence}")

    def test_decisions_are_hand_step_tasks_linked_as_blocking(self):
        for rel in ROLES + ["rules/reason-classes.md"]:
            self.assertIn("Hand step: decide <question> for <REF>", flat(rel), rel)
        self.assertIn("linked as blocking", flat("roles/groomer.md"))

    def test_project_moves_are_decisions(self):
        self.assertRegex(flat("roles/groomer.md"), r"Moving a ticket between projects is a decision")
        self.assertRegex(flat("rules/reason-classes.md"), r"Moving a ticket between projects is a decision")


class GroomerChecks(unittest.TestCase):
    def test_each_check_names_its_class(self):
        t = flat("roles/groomer.md")
        for check, cls in [("Product and repository", "more than one repo"), ("Type", "wrong type"),
                           ("Criteria", "missing verify step"), ("No hand step mixed in", "needs a hand step"),
                           ("Estimate", "too big"), ("Closure check", "blocked outside project"),
                           ("No open decision", "needs a decision")]:
            self.assertRegex(t, rf"\*\*{re.escape(check)}\.\*\* Fails with class [^.]*`{cls}`")

    def test_test_blockers_are_linked_and_split_carries_project_and_priority(self):
        t = flat("roles/groomer.md")
        self.assertRegex(t, r"verify step or test can only pass once another ticket is done has that ticket linked as blocking")
        self.assertRegex(t, r"split into one-repo tickets, each carrying the parent's project, priority")


class CoderStop(unittest.TestCase):
    def test_stop_step_hands_back_with_a_class_and_ends_the_lease(self):
        stops = flat("roles/coder.md").split("## Stops", 1)[1]
        self.assertIn("reason class", stops)
        self.assertIn("`end_lease`", stops)
        self.assertIn("never refuses silently", stops)
        hand_back = stops.split("Every other stop after the lease", 1)[1]
        self.assertLess(hand_back.index("hand-back: <class>"), hand_back.index("`end_lease`"))

    def test_step_2_stops_comment_and_end_the_lease_without_a_status_move(self):
        # A hand-back would move a ticket that is not this run's to move (another agent's claim, pr_open, qa, closed).
        stops = flat("roles/coder.md").split("## Stops", 1)[1]
        exceptions = stops.split("Every other stop after the lease", 1)[0]
        for stop in ("the kill switch", "out of scope", "another agent holding the claim",
                     "not groomed or in progress"):
            self.assertIn(stop, exceptions)
        self.assertRegex(exceptions, r"leave the status where it is")
        self.assertRegex(exceptions, r"`stop: <one-line reason>`, call `end_lease` \(reason `released`\)")
        self.assertIn("no status move", exceptions)


class SharedWaitsBullet(unittest.TestCase):
    def test_a_role_still_on_person_waits_says_so_and_names_its_follow_up(self):
        for rel in ("roles/coder.md", "roles/pr-fixer.md"):
            self.assertIn("A decision follows the role's Stops.", flat(rel), rel)
        fixer_stops = flat("roles/pr-fixer.md").split("## Stops", 1)[1]
        self.assertIn("on a wait for a person's decision", fixer_stops)
        self.assertRegex(fixer_stops, r"still asks for a person's decision with a wait.*SKILLS-249")


if __name__ == "__main__":
    unittest.main()
