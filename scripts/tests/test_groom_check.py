"""groom_check.py decides the groom skill's mechanical checks, and the skill runs it.
Run: python3 -m unittest scripts.tests.test_groom_check -v"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts import groom_check as gc

ROOT = Path(__file__).resolve().parents[2]
SKILL = (ROOT / "skills" / "groom" / "SKILL.md").read_text(encoding="utf-8")
RULE = (ROOT / "rules" / "at-stake.md").read_text(encoding="utf-8")
EXAMPLE = ("- 1 access: an agent with the role can rename labels. "
           "Paths: services/tickets/internal/access/")


def ticket(**over):
    base = {"ref": "EX-1", "type": "code", "status": "backlog", "title": "Fix it", "product": "p", "project": "PRJ-1",
            "description": "Change `a/b.py`.\n\n## At stake\nnone",
            "criteria": [{"text": "done", "verify": "pytest passes"}],
            "permissions": ["None needed"], "estimate_units": 2,
            "blocked_by": [], "waits": [], "waiting": False, "lease": None}
    return {**base, **over}


def verdict(step, t=None, linked=(), repo=None):
    results = {name: (v, d) for name, v, d in gc.check(gc.Board(t or ticket(), linked), repo)}
    return results[step]


class EachStep(unittest.TestCase):
    def assertVerdict(self, got, want, detail=""):
        self.assertEqual(got[0], want, got)
        self.assertIn(detail, got[1])

    def test_matches_the_code(self):
        with tempfile.TemporaryDirectory() as repo:
            (Path(repo) / "a").mkdir()
            (Path(repo) / "a" / "b.py").write_text("")
            self.assertVerdict(verdict("Matches the code", repo=repo), "pass", "a/b.py")
            gone = ticket(description="Change `a/gone.py`.")
            self.assertVerdict(verdict("Matches the code", gone, repo=repo), "needs a look", "a/gone.py")
        self.assertVerdict(verdict("Matches the code"), "needs a look", "no checkout")

    def test_a_bare_file_name_is_found_anywhere_in_the_checkout(self):
        with tempfile.TemporaryDirectory() as repo:
            (Path(repo) / "deep").mkdir()
            (Path(repo) / "deep" / "x.yaml").write_text("")
            self.assertVerdict(verdict("Matches the code", ticket(description="`x.yaml`"), repo=repo), "pass")

    def test_a_path_without_backticks_is_a_named_file_and_a_url_is_not(self):
        with tempfile.TemporaryDirectory() as repo:
            t = ticket(description="Add scripts/new.py, see https://example.com/a/b.md.")
            got = verdict("Matches the code", t, repo=repo)
            self.assertEqual(got[0], "needs a look")
            self.assertTrue(got[1].endswith(": scripts/new.py"), got)

    def test_no_loops(self):
        other = ticket(ref="EX-2")
        self.assertVerdict(verdict("No loops", ticket(blocks=["EX-2"]), [other]), "pass")
        back = ticket(ref="EX-3", blocks=["EX-1"])
        mid = ticket(ref="EX-2", links=[{"kind": "blocks", "target": "EX-3"}])
        self.assertVerdict(verdict("No loops", ticket(blocks=["EX-2"]), [mid, back]), "fail",
                           "needs a decision: EX-1 blocks EX-2 blocks EX-3 blocks EX-1")
        self.assertVerdict(verdict("No loops", ticket(blocked_by=["EX-9"])), "needs a look", "EX-9")

    def test_a_closed_ticket_holds_no_loop(self):
        done = ticket(ref="EX-2", status="closed", blocks=["EX-1"])
        self.assertVerdict(verdict("No loops", ticket(blocks=["EX-2"]), [done]), "pass")

    def test_a_loop_among_the_blockers_or_the_blocked_counts(self):
        a = ticket(ref="EX-2", blocks=["EX-3"])
        b = ticket(ref="EX-3", blocks=["EX-2"])
        for key in ("blocked_by", "blocks"):
            self.assertVerdict(verdict("No loops", ticket(**{key: ["EX-2"]}), [a, b]), "fail",
                               "needs a decision: EX-2 blocks EX-3 blocks EX-2")

    def test_product_and_repository(self):
        step = "Product and repository"
        self.assertVerdict(verdict(step, ticket(description="Open the iris page.")), "pass", "none")
        self.assertVerdict(verdict(step, ticket(product=None)), "fail", "wrong product")
        two = ticket(description="Change platform-bootstrap.",
                     permissions=["Open a PR in homelab-infra through Agent Author PR"])
        self.assertVerdict(verdict(step, two), "needs a look", "homelab-infra (permissions)")

    def test_a_plain_word_repository_counts_only_where_it_means_the_repository(self):
        found = gc.named_repositories(ticket(description="The skills label. A PR in MichaelHeaton/nexus.",
                                             labels=["skills", "repo/iris"]))
        self.assertEqual(sorted(found), ["iris", "nexus"])

    def test_a_repository_under_another_known_owner_counts(self):
        two = ticket(description="Change SpecterRealm/specterrealm-core and open a PR in homelab-infra.")
        self.assertVerdict(verdict("Product and repository", two), "needs a look", "specterrealm-core")

    def test_a_known_repository_without_its_owner_counts(self):
        for text in ("repo/specterrealm-core and homelab-infra", "homelab-infra PR; specterrealm-core PR"):
            with self.subTest(text=text):
                two = ticket(description=text)
                self.assertVerdict(verdict("Product and repository", two), "needs a look", "specterrealm-core")

    def test_a_repo_label_in_the_text_ends_at_the_full_name(self):
        found = gc.named_repositories(ticket(description="It carries repo/nexus-sandbox."))
        self.assertEqual(sorted(found), ["nexus-sandbox"])

    def test_criteria(self):
        self.assertVerdict(verdict("Criteria"), "pass")
        self.assertVerdict(verdict("Criteria", ticket(criteria=[])), "fail", "missing verify step")
        bare = ticket(criteria=[{"text": "a", "verify": "x"}, {"text": "b", "verify": " "}])
        self.assertVerdict(verdict("Criteria", bare), "fail", "criterion 2")

    def test_permissions(self):
        self.assertVerdict(verdict("Permissions"), "pass")
        self.assertVerdict(verdict("Permissions", ticket(permissions=[])), "fail", "other")

    def test_estimate(self):
        self.assertVerdict(verdict("Estimate", ticket(estimate_units=7)), "pass")
        for bad in (None, 8):
            self.assertVerdict(verdict("Estimate", ticket(estimate_units=bad)), "fail", "too big")

    def test_task_runbook(self):
        step = "Task: runbook"
        for text in ("## Runbook\n```sh\nmake x\n```", "Follow docs/runbooks/x.md"):
            self.assertVerdict(verdict(step, ticket(type="task", description=text)), "pass")
        log = ticket(type="task", description="It fails:\n```\nError: boom\n```")
        self.assertVerdict(verdict(step, log), "needs a look", "no runbook heading")
        linked = ticket(type="task", description="Do it.",
                        criteria=[{"text": "done", "verify": "docs/runbooks/x.md step 3 prints ok"}])
        self.assertVerdict(verdict(step, linked), "pass", "linked")
        self.assertVerdict(verdict(step, ticket(type="task", description="Click it.")), "fail", "needs a hand step")
        self.assertVerdict(verdict(step, ticket(type="task", description="Ask for the runbook.")), "needs a look")

    def test_alert_clear_check(self):
        step = "Alert: clear check"
        self.assertVerdict(verdict(step, ticket(type="alert")), "pass", "verify line")
        self.assertVerdict(verdict(step, ticket(type="alert", criteria=[])), "fail", "missing verify step")

    def test_hand_step_task(self):
        step = "Hand-step task"
        good = ticket(ref="EX-2", type="task", title="Hand step: seed a key for EX-1", origin="EX-1", assignee="Sam")
        self.assertVerdict(verdict(step, good), "pass", "verify line")
        self.assertVerdict(verdict(step, {**good, "assignee": None}), "fail", "no assignee")
        self.assertVerdict(verdict(step, {**good, "origin": "EX-7"}), "fail", "origin is EX-7")
        self.assertVerdict(verdict(step, {**good, "criteria": []}), "fail", "missing verify step")
        loose = {**good, "project": None}
        self.assertVerdict(verdict(step, loose), "needs a look", "project")
        self.assertVerdict(verdict(step, loose, [ticket()]), "fail", "the origin has one")
        self.assertVerdict(verdict(step, loose, [ticket(project=None)]), "pass")

    def test_blocked_outside_the_project(self):
        step = "Blocked outside the project"
        near = ticket(ref="EX-2", blocked_by=["EX-3"])
        far = ticket(ref="EX-3", project="PRJ-2")
        self.assertVerdict(verdict(step, ticket(blocked_by=["EX-2"]), [near, far]), "pass",
                           "outside the project: EX-3")
        self.assertVerdict(verdict(step), "pass", "none")
        self.assertVerdict(verdict(step, ticket(blocked_by=["EX-9"])), "needs a look", "EX-9")

    def test_work_already_carried(self):
        step = "Split: work already carried"
        self.assertVerdict(verdict(step), "pass")
        self.assertVerdict(verdict(step, ticket(origin_children=["EX-4"]), [ticket(ref="EX-5", origin="EX-1")]),
                           "needs a look", "EX-4, EX-5")


class AtStake(unittest.TestCase):
    def got(self, part, **over):
        return verdict("At stake", ticket(description=f"## Why\nx\n\n{part}\n## Not in this ticket\n- y", **over))

    def assertRefused(self, part, detail, **over):
        got = self.got(part, **over)
        self.assertEqual(got[0], "fail", got)
        self.assertIn(detail, got[1])

    def test_the_example_in_the_rule_passes(self):
        self.assertIn(f"\n## At stake\n{EXAMPLE}\n", RULE)
        self.assertEqual(self.got(f"## At stake\n{EXAMPLE}\n")[0], "pass")

    def test_none_passes(self):
        self.assertIn("\n## At stake\nnone\n", RULE)
        self.assertEqual(self.got("## At stake\nnone\n")[0], "pass")

    def test_one_line_per_condition_with_several_paths_passes(self):
        part = f"## At stake\n{EXAMPLE}\n- 4 revert: the old column is dropped. Paths: db/migrations/, db/schema.sql\n"
        self.assertEqual(self.got(part)[0], "pass")

    def test_a_code_or_bug_ticket_with_no_part_is_refused(self):
        for kind in ("code", "bug"):
            with self.subTest(kind=kind):
                self.assertRefused("", "no `## At stake` part", type=kind)

    def test_other_types_need_no_part(self):
        for kind in ("task", "story", "alert"):
            self.assertEqual(self.got("", type=kind)[0], "pass")

    def test_a_condition_number_outside_1_to_4_is_refused(self):
        for number in ("0", "5", "12"):
            with self.subTest(number=number):
                self.assertRefused(f"## At stake\n- {number} access: x. Paths: a/\n", f"no condition {number}")

    def test_a_condition_line_with_no_words_is_refused(self):
        for line in ("- 1 access: Paths: a/", "- 1 access: . Paths: a/"):
            with self.subTest(line=line):
                self.assertRefused(f"## At stake\n{line}\n", "no words")

    def test_a_condition_line_with_no_path_is_refused(self):
        for line in ("- 1 access: a role can rename.", "- 1 access: a role can rename. Paths:",
                     "- 1 access: a role can rename. Paths: the access folder",
                     "- 1 access: a role can rename. Paths: none",
                     "- 1 access: a role can rename. Paths: TBD",
                     "- 1 access: a role can rename. Paths: unknown",
                     "- 1 access: a role can rename. Paths: N/A",
                     "- 1 access: a role can rename. Paths: a/, tbd"):
            with self.subTest(line=line):
                self.assertRefused(f"## At stake\n{line}\n", "no path")

    def test_a_name_that_does_not_fit_the_number_is_refused(self):
        self.assertRefused("## At stake\n- 2 access: x. Paths: a/\n", "condition 2 is named `data`")

    def test_anything_else_in_the_part_is_refused(self):
        for part in ("## At stake\n", "## At stake\nNothing much.\n", f"## At stake\nnone\n{EXAMPLE}\n",
                     "## At stake\nnone\n\n## At stake\nnone\n"):
            with self.subTest(part=part):
                self.assertEqual(self.got(part)[0], "fail")


class CommandLine(unittest.TestCase):
    def run_main(self, data):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ticket.json"
            path.write_text(data)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                return gc.main([str(path)]), out.getvalue()

    def test_a_saved_ticket_read_gives_one_line_per_step(self):
        code, out = self.run_main(json.dumps({"ticket": ticket(), "history_tail": []}))
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 12)

    def test_exit_codes_for_a_failed_step_and_an_unreadable_file(self):
        self.assertEqual(self.run_main(json.dumps(ticket(permissions=[])))[0], 1)
        self.assertEqual(self.run_main("not json")[0], 2)


class MissingFields(unittest.TestCase):
    def run_main(self, *tickets):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for n, data in enumerate(tickets):
                paths.append(str(Path(d) / f"{n}.json"))
                Path(paths[-1]).write_text(json.dumps(data))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = gc.main(paths)
        return code, out.getvalue(), err.getvalue()

    def without(self, field, **over):
        data = ticket(**over)
        del data[field]
        return data

    def test_a_ticket_without_a_field_stops_the_check_and_names_it(self):
        for field in ("blocked_by", "waits", "waiting", "lease"):
            code, out, err = self.run_main(self.without(field))
            self.assertEqual((code, out), (2, ""), field)
            self.assertIn(f"EX-1 has no `{field}` field", err)
            self.assertIn("save the whole ticket read", err)

    def test_a_linked_ticket_without_blocked_by_stops_the_check(self):
        code, out, err = self.run_main(ticket(), self.without("blocked_by", ref="EX-2"))
        self.assertEqual((code, out), (2, ""))
        self.assertIn("EX-2 has no `blocked_by` field", err)
        self.assertIn("save the whole ticket read", err)

    def test_a_linked_ticket_needs_only_blocked_by(self):
        linked = ticket(ref="EX-2")
        for field in ("waits", "waiting", "lease"):
            del linked[field]
        self.assertEqual(self.run_main(ticket(), linked)[0], 0)

    def test_empty_fields_give_the_same_answer_as_empty_lists(self):
        plain = self.run_main(ticket(), ticket(ref="EX-2"))
        self.assertEqual(plain[0], 0)
        for empty in (None, False):
            fields = dict.fromkeys(("blocked_by", "waits", "waiting", "lease"), empty)
            self.assertEqual(self.run_main(ticket(**fields), ticket(ref="EX-2", blocked_by=empty)), plain)


class TheSkillRunsIt(unittest.TestCase):
    def test_the_skill_runs_the_script_first(self):
        self.assertIn("scripts/groom_check.py", SKILL.split("## A ticket is ready when")[0])


if __name__ == "__main__":
    unittest.main()
