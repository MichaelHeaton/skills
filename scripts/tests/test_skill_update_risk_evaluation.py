"""The update-risk-evaluation skill, its config and script, and the update-evaluator role.
Run: python3 -m unittest scripts.tests.test_skill_update_risk_evaluation -v"""
import contextlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "update-risk-evaluation"
SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
CONFIG = json.loads((SKILL_DIR / "config.json").read_text(encoding="utf-8"))
ROLE = (ROOT / "roles" / "update-evaluator.md").read_text(encoding="utf-8")
SCENARIOS = json.loads((ROOT / "evals" / "update-risk-evaluation" / "scenarios.json").read_text(encoding="utf-8"))

_spec = importlib.util.spec_from_file_location("update_eval", SKILL_DIR / "scripts" / "update_eval.py")
update_eval = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(update_eval)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = update_eval.main(argv)
    return code, out.getvalue(), err.getvalue()


def frontmatter(text):
    return dict(line.split(": ", 1) for line in text.split("---", 2)[1].strip().splitlines())


SAMPLE = """update evaluation: Example 1.4.2 -> 1.5.0

**Versions:** Example 1.4.2 -> 1.5.0, minor (inferred from the version numbers)
**What changes:**
- New export option (https://example.org/releases/1.5.0)
**Breaking changes and migrations:**
- none found in https://example.org/releases/1.5.0
**Mitigations before updating:**
- verified backup
**Risk:** medium
- Database schema migration on first start (https://example.org/releases/1.5.0)
**Recommended cook time:** 11 days (minor base 7 days, risk medium x1.5, rounded up)
**Sources:** https://example.org/releases/1.5.0
**Unknown:** nothing
"""


class SkillFile(unittest.TestCase):
    def test_frontmatter_is_name_description_and_the_config_it_reads(self):
        fm = frontmatter(SKILL)
        self.assertEqual(list(fm), ["name", "description", "reads"])
        self.assertEqual(fm["name"], "update-risk-evaluation")
        self.assertLess(len(fm["description"].strip('"')), 300)

    def test_comment_format_has_every_field_in_order(self):
        block = SKILL.split("## Comment format", 1)[1].split("```text", 1)[1].split("```", 1)[0]
        positions = [block.find(field) for field in update_eval.FIELDS]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))

    def test_skill_states_no_cook_time_numbers(self):
        # The waits live in config.json only; a number of days in the prose would drift from it.
        self.assertIsNone(re.search(r"\b\d+\s+days?\b", SKILL))

    def test_skill_states_the_cook_time_rule_the_script_uses(self):
        step = SKILL.split("## Rate it", 1)[1].split("\n## ", 1)[0]
        for text in ("cook_time_days[<bump class>]", "risk_wait_multiplier[<rating>]", "rounded up to whole days",
                     "required_mitigations[<bump class>]", "risk_mitigations[<rating>]",
                     "(<bump class> base <base> days, risk <rating> x<multiplier>, rounded up)"):
            self.assertIn(text, step)
        code, out, _ = run(["cook-time", "--current", "1.4.2", "--target", "1.5.0", "--risk", "medium"])
        self.assertEqual(code, 0)
        self.assertIn("cook time: 11 days (minor base 7 days, risk medium x1.5, rounded up)", out)

    def test_skill_steps_need_no_shell(self):
        mentions = [line for line in SKILL.splitlines() if "update_eval.py" in line]
        self.assertEqual(len(mentions), 1)
        self.assertIn("where you have a shell", mentions[0])

    def test_skill_is_read_only(self):
        self.assertIn("Never apply, download, stage or schedule the update", SKILL)

    def test_unread_notes_guide_or_advisory_rates_high(self):
        unfinished = SKILL.split("## If you cannot finish", 1)[1]
        high = unfinished.split("rate it **high**", 1)[0]
        for source in ("release notes", "upgrade guide", "advisory"):
            with self.subTest(source):
                self.assertIn(source, high)
        bullet = SKILL.split("- **high:**", 1)[1].split("**Cook time:**", 1)[0]
        self.assertIn("upgrade guide or advisory you could not read", " ".join(bullet.split()))

    def test_limit_allows_the_role_bookkeeping(self):
        limits = " ".join(SKILL.split("## Limits", 1)[1].split("\n## ", 1)[0].split())
        self.assertIn("only write, besides the ticket bookkeeping your role allows", limits)


class Config(unittest.TestCase):
    def test_agreed_defaults(self):
        days = CONFIG["cook_time_days"]
        self.assertEqual((days["patch"], days["minor"]), (2, 7))
        self.assertGreater(days["major"], days["minor"])

    def test_high_risk_lengthens_every_wait_and_low_does_not_shorten(self):
        for bump in update_eval.BUMPS:
            low, _ = update_eval.cook_time(CONFIG, bump, "low")
            high, _ = update_eval.cook_time(CONFIG, bump, "high")
            self.assertEqual(low, CONFIG["cook_time_days"][bump])
            self.assertGreater(high, low)

    def test_major_requires_the_extra_mitigations(self):
        _, mitigations = update_eval.cook_time(CONFIG, "major", "low")
        for item in ("verified backup", "staged or canary rollout", "rollback plan"):
            self.assertIn(item, mitigations)

    def test_changing_the_config_changes_the_output(self):
        changed = json.loads(json.dumps(CONFIG))
        changed["cook_time_days"]["patch"] = 5
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps(changed), encoding="utf-8")
            code, out, _ = run(["cook-time", "--current", "1.0.0", "--target", "1.0.1", "--risk", "low",
                                "--config", str(path)])
        self.assertEqual(code, 0)
        self.assertIn("cook time: 5 days", out)

    def test_incomplete_config_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"cook_time_days": {"patch": 2}}), encoding="utf-8")
            code, _, err = run(["cook-time", "--current", "1.0.0", "--target", "1.0.1", "--risk", "low",
                                "--config", str(path)])
        self.assertEqual(code, 2)
        self.assertIn("lacks", err)


class Script(unittest.TestCase):
    def test_bump_inference(self):
        for current, target, want in (("1.4.2", "1.4.3", "patch"), ("1.4.2", "1.5.0", "minor"),
                                      ("1.4", "2.0", "major"), ("v1.4.2", "v1.4.2.1", "patch"),
                                      ("2026.11.0", "2026.12.0", "minor"), ("7.2", "7.2.1", "patch")):
            with self.subTest(current=current, target=target):
                self.assertEqual(update_eval.infer_bump(current, target), want)

    def test_bad_versions_are_refused(self):
        for current, target in (("1.5.0", "1.4.9"), ("1.4.2", "1.4.2"), ("stable", "1.0")):
            with self.subTest(current=current, target=target):
                code, _, err = run(["cook-time", "--current", current, "--target", target, "--risk", "low"])
                self.assertEqual(code, 2)
                self.assertIn("error:", err)

    def test_given_bump_overrides_the_numbers(self):
        code, out, _ = run(["cook-time", "--current", "2026.12.3", "--target", "2027.1.0", "--risk", "low",
                            "--bump", "minor"])
        self.assertEqual(code, 0)
        self.assertIn("bump: minor (given", out)

    def test_output_lines(self):
        code, out, _ = run(["cook-time", "--current", "1.4.2", "--target", "1.5.0", "--risk", "medium"])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines[0], "bump: minor (inferred from the version numbers, 1.4.2 -> 1.5.0)")
        self.assertEqual(lines[1], "cook time: 11 days (minor base 7 days, risk medium x1.5, rounded up)")
        self.assertEqual(lines[2], "required mitigations: verified backup")

    def test_check_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.md"
            good.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(run(["check-comment", str(good)])[:2], (0, "all fields present\n"))
            bad = Path(tmp) / "bad.md"
            bad.write_text(SAMPLE.replace("**Risk:** medium", "Risk: medium"), encoding="utf-8")
            code, out, _ = run(["check-comment", str(bad)])
        self.assertEqual(code, 1)
        self.assertIn("**Risk:**", out)


class Evals(unittest.TestCase):
    def test_scenarios_match_the_script(self):
        cases = [case for case in SCENARIOS if "expect_cook_time_days" in case]
        self.assertTrue(cases)
        for case in cases:
            with self.subTest(case["name"]):
                argv = ["cook-time", "--current", case["current"], "--target", case["target"],
                        "--risk", case["expect_risk"], "--bump", case["expect_bump"]]
                code, out, _ = run(argv)
                self.assertEqual(code, 0)
                self.assertIn(f"cook time: {case['expect_cook_time_days']} days", out)


class Role(unittest.TestCase):
    def test_tool_list_is_read_and_ticket_comment_only(self):
        tools = frontmatter(ROLE)["tools"].strip("[]").split(", ")
        self.assertEqual(sorted(tools), ["ticket_comment", "ticket_read", "web_fetch"])

    def test_role_prompt_needs_no_shell(self):
        # The role has no shell, so its steps must not depend on running the skill's script.
        prompt = ROLE.split("## Prompt", 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("update_eval.py", prompt)
        self.assertNotIn("`check-comment`", prompt)
        self.assertNotIn("`cook-time`", prompt)
        self.assertIn("config.json", prompt)

    def test_role_exempts_the_friction_ticket_rule(self):
        prompt = ROLE.split("## Prompt", 1)[1].split("\n## ", 1)[0]
        self.assertIn("rule 11 (friction gets its own ticket) does not apply", prompt)
        self.assertIn("under **Unknown**", prompt)
        self.assertIn("no ticket creation", ROLE)

    def test_no_doc_cites_a_numbered_step_of_the_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name, text in (("README.md", readme), ("roles/update-evaluator.md", ROLE)):
            with self.subTest(name):
                self.assertNotRegex(text, r"skill's step \d")

    def test_role_uses_the_skill_and_never_applies(self):
        self.assertIn("../skills/update-risk-evaluation/SKILL.md", ROLE)
        self.assertIn("never applies an update", ROLE)
        self.assertIn("claim_lease", ROLE)


if __name__ == "__main__":
    unittest.main()
