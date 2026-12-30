"""scripts/skill_fixtures.py runs a changed skill's evals/<skill>/ scenarios through a runner and prints pass or
fail per scenario; a skill with no scenarios is reported as no fixtures, not as a pass.
Run: python3 -m unittest scripts.tests.test_skill_fixtures -v"""
import io
import json
import re
import shlex
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import skill_fixtures as sf  # noqa: E402

MORNING = json.loads((ROOT / "evals" / "morning" / "scenarios.json").read_text())


def fake_runner(tmp, body):
    """A runner command whose script reads the prompt on stdin and runs `body` (Python) with it as `prompt`."""
    path = Path(tmp) / "runner.py"
    path.write_text("import sys\nprompt = sys.stdin.read()\n" + body)
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(path))}"


def make_repo(tmp, skill="demo", scenarios=None):
    root = Path(tmp) / "repo"
    (root / "skills" / skill).mkdir(parents=True)
    (root / "skills" / skill / "SKILL.md").write_text("---\nname: demo\n---\nSay hello.\n")
    if scenarios is not None:
        (root / "evals" / skill).mkdir(parents=True)
        (root / "evals" / skill / "scenarios.json").write_text(json.dumps(scenarios))
    return root


class Paths(unittest.TestCase):
    def test_a_role_with_evals_maps_and_runs_from_its_role_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "roles").mkdir()
            (root / "roles" / "groomer.md").write_text("Role: groomer. Say split.\n")
            (root / "roles" / "qa.md").write_text("Role: qa.\n")
            (root / "evals" / "groomer").mkdir(parents=True)
            (root / "evals" / "groomer" / "scenarios.json").write_text(
                json.dumps([{"name": "s", "expect_lines": ["split"]}]))
            self.assertEqual(sf.skills_from_paths(["roles/groomer.md", "roles/qa.md"], root), ["groomer"])
            self.assertEqual(sf.source_file("groomer", root), root / "roles" / "groomer.md")
            out = io.StringIO()
            code = sf.run(["groomer"], runner=fake_runner(tmp, "assert 'Say split.' in prompt\nprint('split')"),
                          runs=1, root=root, out=out)
            self.assertEqual(code, 0, out.getvalue())
            self.assertIn("PASS groomer/scenarios.json: s", out.getvalue())

    def test_a_role_brings_the_files_its_frontmatter_lists(self):
        # The coder role points to the coder prompt; without this a run would see the pointer and not the steps.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "roles").mkdir()
            role = root / "roles" / "demo.md"
            (root / "steps.md").write_text("STEP ONE")
            role.write_text("---\nname: demo\nreads: [steps.md]\n---\nFollow steps.md.\n")
            self.assertTrue(sf.loaded_text(role, root).endswith("--- steps.md ---\nSTEP ONE"))
            role.write_text("---\nname: demo\n---\nreads: [steps.md]\n")
            self.assertNotIn("STEP ONE", sf.loaded_text(role, root))
            role.write_text("---\nname: demo\nreads: [gone.md]\n---\n")
            with self.assertRaises(FileNotFoundError):
                sf.loaded_text(role, root)
        self.assertIn("Kill switch: get_ticket", sf.loaded_text(ROOT / "roles" / "coder.md"))

    def test_a_file_listed_in_reads_selects_each_skill_and_role_that_reads_it(self):
        paths = sf.skills_from_paths(["rules/at-stake.md"])
        self.assertIn("groom", paths)
        self.assertIn("groomer", paths)

    def test_role_evals_in_this_repo_have_their_role_file(self):
        for d in sorted((ROOT / "evals").iterdir()):
            with self.subTest(evals=d.name):
                self.assertIsNotNone(sf.source_file(d.name, ROOT), f"evals/{d.name} has no skill or role file")

    def test_changed_paths_map_to_skills_once(self):
        paths = ["skills/morning/SKILL.md", "evals/morning/scenarios.json", "evals/iris-tickets/scenarios.json",
                 "roles/qa.md", "README.md"]
        self.assertEqual(sf.skills_from_paths(paths), ["morning", "iris-tickets"])

    def test_bad_pr_ref_is_a_usage_error(self):
        self.assertEqual(sf.main(["--pr", "not-a-pr"]), 2)

    def test_no_changed_skill_is_not_an_error(self):
        self.assertEqual(sf.main(["roles/qa.md"]), 0)


class Routine(unittest.TestCase):
    """A routine's scenarios must grade the prompt the routine runs, not the role file beside it."""

    def repo(self, tmp):
        root = Path(tmp) / "repo"
        for path, text in (("roles/pr-reviewer.md", "ROLE TEXT\n"),
                           ("profiles/routines/pr-reviewer.md", "ROUTINE TEXT\n"),
                           ("roles/pr-reviewer-reference/finding-tickets.md", "FILING TEXT\n"),
                           ("evals/pr-reviewer/routine.json", '[{"name": "r", "expect_lines": ["ok"]}]'),
                           ("evals/pr-reviewer/scenarios.json", '[{"name": "s", "expect_lines": ["ok"]}]')):
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)
        return root

    def prompts(self, root):
        out = io.StringIO()
        sf.run(["pr-reviewer"], dry_run=True, root=root, out=out)
        routine, role = out.getvalue().split("DRY RUN pr-reviewer/scenarios.json")
        return routine, role

    def test_routine_scenarios_run_against_the_routine_prompt_and_its_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            routine, role = self.prompts(self.repo(tmp))
            self.assertIn("ROUTINE TEXT", routine)
            self.assertIn("FILING TEXT", routine)
            self.assertNotIn("ROLE TEXT", routine)
            self.assertIn("ROLE TEXT", role)
            self.assertNotIn("ROUTINE TEXT", role)

    def test_a_changed_routine_prompt_or_reference_selects_its_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.repo(tmp)
            for path in ("profiles/routines/pr-reviewer.md", "roles/pr-reviewer-reference/finding-tickets.md"):
                with self.subTest(path=path):
                    self.assertEqual(sf.skills_from_paths([path], root), ["pr-reviewer"])
            self.assertEqual(sf.skills_from_paths(["profiles/routines/groomer.md"], root), [])

    def test_a_missing_reference_fails_the_routine_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.repo(tmp)
            (root / "roles" / "pr-reviewer-reference" / "finding-tickets.md").unlink()
            out = io.StringIO()
            code = sf.run(["pr-reviewer"], runner=fake_runner(tmp, "print('ok')"), runs=1, root=root, out=out)
            self.assertEqual(code, 1, out.getvalue())
            self.assertIn("FAIL pr-reviewer/routine.json", out.getvalue())

    def test_this_repo_routine_scenarios_carry_the_routine_prompt(self):
        texts = [p.read_text(encoding="utf-8") for p in sf.source_files("pr-reviewer", "routine.json")]
        self.assertIn("You are the PR reviewer agent", texts[0])
        self.assertIn("# Tickets for review findings", texts[1])

    def test_every_file_the_coder_prompt_names_is_loaded_and_selects_its_scenarios(self):
        prompt = (sf.ROOT / "profiles" / "routines" / "coder.md").read_text(encoding="utf-8")
        named = {f"roles/coder-reference/{name}" for name in re.findall(r"([\w-]+\.md)", prompt)
                 if (sf.ROOT / "roles" / "coder-reference" / name).is_file()}
        self.assertTrue(named)
        named |= set(re.findall(r"rules/[\w-]+\.md", prompt))
        self.assertIn("rules/hand-steps.md", named)
        self.assertEqual(named - set(sf.routine_paths("coder")), set())
        for path in sorted(named):
            with self.subTest(path=path):
                readers = ["coder", "groomer"] if path == "rules/hand-steps.md" else ["coder"]
                self.assertEqual(sf.skills_from_paths([path]), readers)
        self.assertTrue(sf.source_files("coder", "routine.json"))


class Grade(unittest.TestCase):
    def test_expect_lines_in_order(self):
        s = {"name": "x", "expect_lines": ["a", "b"]}
        self.assertEqual(sf.grade(s, "a\nzz\nb\n"), [])
        self.assertTrue(sf.grade(s, "b\na\n"))

    def test_has_and_lacks(self):
        s = {"name": "x", "expect_ticket_has": ["grade D"], "expect_ticket_lacks": ["web link"]}
        self.assertEqual(sf.grade(s, "grade D"), [])
        self.assertEqual(len(sf.grade(s, "web link")), 2)

    def test_max_words_counts_the_output_without_its_result_line(self):
        s = {"name": "x", "expect_reply_has": ["a"], "expect_reply_max_words": 3}
        self.assertEqual(sf.grade(s, 'a b c\nRESULT: {"not": "counted"}'), [])
        self.assertEqual(sf.grade(s, "a b c d"), ["expect_reply_max_words: 4 words, at most 3"])
        self.assertTrue(sf.grade({"name": "x", "expect_reply_max_words": 3}, ""))

    def test_scalar_expectations_read_the_last_result_line(self):
        s = {"name": "x", "expect_work_type": "unplanned_work"}
        self.assertEqual(sf.grade(s, 'RESULT: {"work_type": "unplanned_work"}'), [])
        self.assertTrue(sf.grade(s, 'RESULT: {"work_type": "internal_projects"}'))
        self.assertEqual(sf.grade(s, "no result"), ["no RESULT: line with a JSON object"])

    def test_scenario_without_expectations_cannot_pass(self):
        self.assertTrue(sf.grade({"name": "x"}, "anything"))

    def test_empty_output_fails_every_kind_of_expectation(self):
        kinds = [{"expect_lines": ["a"]}, {"expect_lines": "a"}, {"expect_x_has": ["a"]}, {"expect_x_has": "a"},
                 {"expect_work_type": "unplanned_work"}, {"expect_cook_time_days": 7}, {"expect_labels": ["a"]},
                 {"expect_flags": {"a": 1}}, {"expect_ok": False}, {"expect_x_lacks": ["a"]},
                 {"expect_lines": []}, {"expect_x_has": []}]
        for kind in kinds:
            with self.subTest(kind=kind):
                self.assertTrue(sf.grade({"name": "x", **kind}, ""))

    def test_empty_output_fails_every_scenario_in_evals(self):
        for f in sorted((ROOT / "evals").glob("*/*.json")):
            for s in json.loads(f.read_text()):
                with self.subTest(file=f.name, scenario=s.get("name")):
                    self.assertTrue(sf.grade(s, ""))

    def test_list_valued_expectation_is_compared_through_the_result_line(self):
        s = {"name": "x", "expect_labels": ["a", "b"]}
        self.assertEqual(sf.result_keys(s), ["labels"])
        self.assertEqual(sf.grade(s, 'RESULT: {"labels": ["a", "b"]}'), [])
        self.assertTrue(sf.grade(s, 'RESULT: {"labels": ["a"]}'))

    def test_string_has_and_lacks_are_one_item_not_characters(self):
        self.assertEqual(sf.grade({"name": "x", "expect_t_has": "abc"}, "xx abc"), [])
        self.assertEqual(sf.grade({"name": "x", "expect_t_has": "abc"}, "a b c"), ["expect_t_has: missing 'abc'"])
        self.assertEqual(sf.grade({"name": "x", "expect_t_has": "z", "expect_t_lacks": "abc"}, "z a b c"), [])


class Prompt(unittest.TestCase):
    def test_prompt_fences_demo_and_hides_expectations(self):
        p = sf.build_prompt("SKILL BODY", MORNING[0])
        self.assertIn("You have no tools in this run.", p)
        self.assertIn("in the DEMO space", p)
        self.assertIn("EX-1", p)
        self.assertNotIn("expect_lines", p)
        self.assertNotIn("**Overdue**", p)
        self.assertIn("SKILL BODY", p)

    def test_scalar_expectation_asks_for_result_line_with_key_only(self):
        p = sf.build_prompt("S", {"name": "x", "prompt": "File it.", "expect_cook_time_days": 7})
        self.assertIn("Request: File it.", p)
        self.assertIn("RESULT: ` then a JSON object with exactly these keys: cook_time_days", p)
        self.assertNotIn(": 7", p)


class Defaults(unittest.TestCase):
    def test_default_runner_has_no_tools_and_no_mcp_servers(self):
        argv = shlex.split(sf.DEFAULT_RUNNER)
        self.assertEqual(argv[:2], ["claude", "-p"])
        self.assertEqual(argv[argv.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", argv)
        self.assertNotIn("--mcp-config", argv)

    def test_main_uses_the_closed_runner_and_three_runs_by_default(self):
        seen = {}
        real = sf.run
        sf.run = lambda _skills, runner, runs, _timeout, _dry_run: seen.update(runner=runner, runs=runs) or 0
        try:
            sf.main(["--skill", "morning"])
        finally:
            sf.run = real
        self.assertEqual(seen, {"runner": sf.DEFAULT_RUNNER, "runs": 3})
        self.assertGreaterEqual(sf.DEFAULT_RUNS, 3)


class Run(unittest.TestCase):
    def test_morning_prints_one_line_per_scenario(self):
        with tempfile.TemporaryDirectory() as tmp:
            # The prompt leaves out the scenario name, so the fake runner answers by the whole fixture.
            answers = []
            for s in MORNING:
                fixture = sf.build_prompt("", s).split("\nFixture:\n", 1)[1].split("\n--- SKILL.md ---", 1)[0]
                result = {k: s[f"expect_{k}"] for k in sf.result_keys(s)}
                lines = s["expect_lines"] + (["RESULT: " + json.dumps(result)] if result else [])
                answers.append([fixture.split("\nEnd your answer", 1)[0].strip(), "\n".join(lines)])
            body = ("import json\nanswers = json.loads(%r)\n"
                    "print(next((v for k, v in answers if 'Fixture:\\n' + k + '\\n' in prompt), ''))\n") % json.dumps(answers)
            out = io.StringIO()
            code = sf.run(["morning"], fake_runner(tmp, body), out=out)
        lines = out.getvalue().splitlines()
        results = [l for l in lines if l.startswith(("PASS ", "FAIL "))]
        scen = [l for l in results if l.startswith(("PASS morning/scenarios.json", "FAIL morning/scenarios.json"))]
        self.assertEqual(len(scen), len(MORNING))
        for s, line in zip(MORNING, scen):
            self.assertEqual(line, f"PASS morning/scenarios.json: {s['name']}")
        self.assertEqual(code, 1)  # the mail-attachments scenarios get no matching answer from this runner
        self.assertTrue(lines[-1].startswith(f"skill-fixtures: {len(MORNING)} passed, "))

    def test_pass_fail_and_output_are_printed(self):
        scenarios = [{"name": "says hello", "expect_lines": ["hello"]},
                     {"name": "says bye", "expect_lines": ["bye"]}]
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(tmp, scenarios=scenarios)
            out = io.StringIO()
            code = sf.run(["demo"], fake_runner(tmp, "print('hello')\n"), runs=1, root=root, out=out)
        text = out.getvalue()
        self.assertIn("PASS demo/scenarios.json: says hello\n  | hello\n", text)
        self.assertIn("FAIL demo/scenarios.json: says bye\n  reason: missing line (in order): bye\n  | hello\n", text)
        self.assertTrue(text.endswith("skill-fixtures: 1 passed, 1 failed\n"))
        self.assertEqual(code, 1)

    def test_skill_with_no_fixtures_is_reported_not_passed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(tmp)
            out = io.StringIO()
            code = sf.run(["demo"], fake_runner(tmp, "print('x')\n"), root=root, out=out)
        self.assertEqual(out.getvalue(), "NO FIXTURES demo: no evals/demo/*.json\n"
                                         "skill-fixtures: 0 passed, 0 failed, no fixtures: demo\n")
        self.assertEqual(code, 3)

    def test_runner_error_is_a_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(tmp, scenarios=[{"name": "s", "expect_lines": ["hello"]}])
            out = io.StringIO()
            code = sf.run(["demo"], fake_runner(tmp, "print('hello')\nsys.exit(4)\n"), runs=1, root=root, out=out)
        self.assertIn("reason: runner exit 4", out.getvalue())
        self.assertEqual(code, 1)

    def test_every_run_must_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(tmp, scenarios=[{"name": "s", "expect_lines": ["hello"]}])
            counter = Path(tmp) / "n"
            body = (f"from pathlib import Path\np = Path({str(counter)!r})\nn = int(p.read_text()) if p.exists() else 0\n"
                    "p.write_text(str(n + 1))\nprint('hello' if n == 0 else 'nope')\n")
            out = io.StringIO()
            code = sf.run(["demo"], fake_runner(tmp, body), runs=2, root=root, out=out)
        self.assertIn("reason: run 2: missing line (in order): hello", out.getvalue())
        self.assertEqual(code, 1)

    def test_dry_run_calls_no_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(tmp, scenarios=[{"name": "s", "expect_lines": ["hello"]}])
            out = io.StringIO()
            code = sf.run(["demo"], "/nonexistent/runner", dry_run=True, root=root, out=out)
        self.assertIn("DRY RUN demo/scenarios.json: s", out.getvalue())
        self.assertEqual(code, 0)


class AtStakeInTheOutput(unittest.TestCase):
    SCENARIO = {"name": "s", "ticket": {"type": "code"}, "expect_lines": ["## At stake"]}

    def got(self, output):
        return sf.grade(self.SCENARIO, output)

    def test_free_text_in_the_part_is_refused(self):
        low = "Low. This is a one-word spelling fix."
        for output in (f"## At stake\n{low}\n", f"## At stake\n\n{low}\n", f"```\n## At stake\n{low}\n```\n",
                       f"## At stake\nnone\n{low}\n", f"## At stake\nnone\n\n## At stake\n{low}\n"):
            with self.subTest(output=output):
                self.assertIn("At stake", " ".join(self.got(output)))

    def test_a_condition_line_that_breaks_the_format_is_refused_after_a_good_one(self):
        output = ("## At stake\n- 1 access: a role can rename. Paths: a/\n\n"
                  "- 2 access: rows are lost. Paths: db/\n")
        self.assertIn("condition 2 is named `data`", " ".join(self.got(output)))

    def test_an_empty_part_is_refused(self):
        self.assertIn("empty", " ".join(self.got("## At stake\n\n## Not in this ticket\n")))

    def test_the_two_forms_pass_and_the_text_around_them_is_not_part_of_them(self):
        for output in ("## At stake\nnone\n\n## Not in this ticket\n- Old tickets.\n",
                       "```\n## At stake\nnone\n```\nLow risk.\n",
                       "## At stake\n```\nnone\n```\n",
                       "## At stake\nnone\n\nComment: groom: groomed\n",
                       "## At stake\n- 1 access: a role can rename. Paths: a/\n\nRisk: low\n",
                       "## At stake\nnone\nRESULT: {}\n",
                       "## At stake\nnone\n---\nComment\n"):
            with self.subTest(output=output):
                self.assertEqual(self.got(output), [])

    def test_a_sentence_that_names_the_part_is_not_the_part(self):
        self.assertEqual(sf.grade({"name": "s", "expect_lines": ["ok"]}, "ok\nI add the `## At stake` part.\n"), [])

    def test_a_groom_or_groomer_run_sees_the_conditions(self):
        rule = (ROOT / "rules" / "at-stake.md").read_text(encoding="utf-8")
        for name in ("groom", "groomer"):
            with self.subTest(name=name):
                self.assertIn(rule, sf.loaded_text(sf.source_file(name, ROOT), ROOT))


if __name__ == "__main__":
    unittest.main()
