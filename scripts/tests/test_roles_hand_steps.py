"""LAB-1441: a step only a person can do becomes its own Hand step ticket assigned to Michael, not text in the PR and
not a person wait on the parent. The coder and pr-fixer roles carry the same rule with every field, the coder routine's
step 6 carries it too, and the design note's lease end says a hand step is a ticket, not a wait.
Run: python3 -m unittest scripts.tests.test_roles_hand_steps -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text):
    return " ".join(text.split())


def section(text, heading):
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"no '## {heading}' section"
    return match.group(1)


def routine_prompt():
    match = re.search(r"```text\n(.*?)\n```", read("profiles/routines/coder.md"), re.S)
    assert match, "no fenced prompt in profiles/routines/coder.md"
    return match.group(1)


# Every field the ticket names; each must appear in the rule wherever it is stated.
FIELDS = [
    "Hand step: <what> for <REF>",
    "same space and product as the parent",
    "type `task`",
    "Owner and assignee: Michael",
    "`urgent` once the parent's pull request is merged",
    "`high` before that",
    "same labels as the parent",
    "`origin` is the parent",
    "`blocks` link to the parent",
    "each command in its own fenced block",
    "what to do if it differs",
    "never carry the steps themselves",
    "merging the pull request",
    "anything an agent can dispatch",
    "A decision is handed back as the role's Stops say",
]


class HandStepRule(unittest.TestCase):
    def test_both_roles_state_the_same_rule_with_every_field(self):
        coder = section(read("roles/coder.md"), "Hand steps")
        fixer = section(read("roles/pr-fixer.md"), "Hand steps")
        self.assertEqual(flat(coder), flat(fixer), "roles/coder.md and roles/pr-fixer.md state different Hand steps rules")
        for field in FIELDS:
            self.assertIn(field, flat(coder), f"Hand steps rule lacks: {field}")

    def test_coder_no_longer_waits_for_a_step_only_a_person_can_take(self):
        text = flat(read("roles/coder.md"))
        # The old step 9 and step 7 sent hand steps to a person wait.
        self.assertNotIn("needs a decision or a step only a person can take, set a wait", text)
        self.assertNotIn("attach the patch to the ticket and set a person wait", text)
        self.assertRegex(text, r"(?i)decision.{0,120}Hand step: decide")
        self.assertNotIn("set a wait of kind `person`", text)
        self.assertIn("Hand step ticket", section(read("roles/coder.md"), "Stops"))

    def test_pr_fixer_links_hand_steps_in_its_comment_and_stops(self):
        text = read("roles/pr-fixer.md")
        self.assertIn("Hand step ticket", section(text, "Stops"))
        self.assertRegex(flat(text), r"(?i)8\. Write one comment.{0,600}Hand step ticket")

    def test_routine_step_6_carries_the_rule(self):
        prompt = routine_prompt()
        step6 = re.search(r"^6\. (.*?)(?=^7\. )", prompt, re.M | re.S).group(1)
        for field in ("Hand step: <what> for <REF>", "Owner and assignee: Michael", "blocks", "origin",
                      "never carry the steps themselves", "A person wait stays only for a decision"):
            self.assertIn(field, step6, f"routine step 6 lacks: {field}")
        self.assertNotIn("attach the patch to the ticket and set a person wait", prompt)
        self.assertNotIn("Set a structured person wait only when something truly needs Michael.", prompt)

    def test_the_urgent_raise_at_merge_has_an_owner(self):
        # skills#68 review, Nit 1: "whoever sees the merge first" named no owner. The raise is the PR watcher's job
        # (LAB-2057); until that lands, Michael raises it. Both roles and the routine's step 6 must say so.
        prompt = routine_prompt()
        step6 = re.search(r"^6\. (.*?)(?=^7\. )", prompt, re.M | re.S).group(1)
        sources = {
            "coder": flat(section(read("roles/coder.md"), "Hand steps")),
            "pr-fixer": flat(section(read("roles/pr-fixer.md"), "Hand steps")),
            "routine step 6": flat(step6),
        }
        for name, text in sources.items():
            with self.subTest(name):
                self.assertNotIn("Whoever sees the merge", text)
                self.assertRegex(text, r"PR watcher raises it.{0,80}LAB-2057.{0,80}until then, Michael raises it")

    def test_design_note_lease_end_names_hand_step_tickets(self):
        text = flat(read("docs/design/agent-factory.md"))
        self.assertRegex(text, r"`released` \(needs a person's decision.{0,200}Hand step ticket")


if __name__ == "__main__":
    unittest.main()
