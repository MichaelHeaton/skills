"""The Markdown structure hooks in comment_lint/mdstructure.py: change-log date order, list structure and runbook
template headings.

Each case builds a small repository in a temp folder and runs the hook's entry point from its root, as pre-commit does.
When pre-commit is installed, one more test runs the hooks with `pre-commit try-repo`. The last class runs the hooks on
this repository's own files.
Run: python3 -m unittest tests.test_md_structure -v
"""
import io
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from comment_lint import mdstructure as md
from tests.test_doc_refs import SELF_EXCLUDE, build
from tests.test_tracker_id_hook import copy_hook_repo, hook

ROOT = Path(__file__).resolve().parents[1]
VENDORED = re.compile(r"^skills/retro/")
HOOKS = ("changelog-date-order", "markdown-list-structure", "runbook-template-headings")


def run(fn, tree, doc):
    tmp, here, out = build(tree), os.getcwd(), io.StringIO()
    os.chdir(tmp)
    try:
        with redirect_stdout(out):
            rc = fn([doc])
    finally:
        os.chdir(here)
        shutil.rmtree(tmp)
    return rc, re.findall(rf"^{re.escape(doc)}:(\d+): ", out.getvalue(), re.M)


def log(*bullets, heading="## Change log"):
    return heading + "\n\n" + "\n".join(f"- {b}" for b in bullets) + "\n"


class Definitions(unittest.TestCase):
    def test_each_hook_is_a_python_hook_named_by_its_console_script(self):
        scripts = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for hook_id in HOOKS:
            with self.subTest(hook=hook_id):
                self.assertEqual((hook(hook_id).get("language"), hook(hook_id).get("entry")), ("python", hook_id))
                self.assertIn(f'\n{hook_id} = "comment_lint.mdstructure:', scripts)

    def test_the_runbook_hook_reads_only_the_runbook_folder(self):
        pattern = hook("runbook-template-headings")["files"]
        self.assertTrue(re.search(pattern, "docs/runbooks/a.md"))
        self.assertTrue(re.search(pattern, "docs/runbooks/sub/a.md"))
        self.assertFalse(re.search(pattern, "docs/a.md"))


class ChangeLog(unittest.TestCase):
    def check(self, text, doc="README.md"):
        return run(md.run_changelog, {doc: text}, doc)

    def test_newest_first_and_oldest_first_logs_pass(self):
        self.assertEqual(self.check(log("2026-12-09 c", "2026-12-05 b", "2026-12-01 a")), (0, []))
        self.assertEqual(self.check(log("2026-12-01 a", "2026-12-05 b", "2026-12-09 c")), (0, []))

    def test_equal_dates_pass(self):
        self.assertEqual(self.check(log("2026-12-05 b", "2026-12-05 a", "2026-12-01 z")), (0, []))

    def test_an_entry_inserted_mid_list_fails_at_its_line(self):
        self.assertEqual(self.check(log("2026-12-09 c", "2026-12-14 new", "2026-12-05 b", "2026-12-01 a")),
                         (1, ["4"]))

    def test_an_entry_added_at_the_wrong_end_fails(self):
        self.assertEqual(self.check(log("2026-12-09 c", "2026-12-05 b", "2026-12-01 a", "2026-12-14 new")),
                         (1, ["6"]))

    def test_other_date_forms_are_read(self):
        text = log("**13 Dec 2026** c", "[Dec 9, 2026] b", "`2026-12-12` oops")
        self.assertEqual(self.check(text), (1, ["5"]))

    def test_only_dated_bullets_under_a_changelog_heading_count(self):
        self.assertEqual(self.check(log("2026-12-01 a", "2026-12-09 b", "2026-12-05 c", heading="## Notes")), (0, []))
        self.assertEqual(self.check(log("2026-12-09 b", "no date", "2026-12-12 c", "2026-12-05 d", heading="# Changelog")),
                         (1, ["5"]))
        self.assertEqual(self.check("## Change log\n\n- 2026-12-09 b\n  - 2026-12-12 nested\n- 2026-12-05 c\n"), (0, []))

    def test_the_section_ends_at_the_next_heading(self):
        text = log("2026-12-09 b", "2026-12-05 a") + "\n## Other\n\n- 2026-12-20 x\n"
        self.assertEqual(self.check(text), (0, []))

    def test_fenced_code_and_an_ignore_comment_are_skipped(self):
        fenced = "## Change log\n\n```\n- 2026-12-01 a\n- 2026-12-09 b\n- 2026-12-05 c\n```\n"
        self.assertEqual(self.check(fenced), (0, []))
        text = "## Change log\n\n- 2026-12-09 c\n- 2026-12-05 b\n<!-- md-structure: ignore -->\n- 2026-12-14 x\n"
        self.assertEqual(self.check(text), (0, []))


class Lists(unittest.TestCase):
    def check(self, text):
        return run(md.run_lists, {"README.md": text}, "README.md")

    def test_a_blank_line_inside_a_tight_list_fails_at_the_item_after_it(self):
        self.assertEqual(self.check("- a\n- b\n\n- c\n- d\n"), (1, ["4"]))

    def test_a_list_with_a_blank_line_between_every_item_passes(self):
        self.assertEqual(self.check("- a\n\n- b\n\n- c\n"), (0, []))

    def test_a_list_whose_items_hold_several_blocks_passes(self):
        self.assertEqual(self.check("- a\n\n  more of a\n- b\n- c\n"), (0, []))

    def test_separate_lists_and_nested_lists_pass(self):
        self.assertEqual(self.check("- a\n- b\n\ntext\n\n- c\n- d\n"), (0, []))
        self.assertEqual(self.check("- a\n  - x\n  - y\n- b\n"), (0, []))
        self.assertEqual(self.check("- a\n- b\n\n1. c\n2. d\n"), (0, []))

    def test_a_blank_line_inside_a_nested_tight_list_fails(self):
        self.assertEqual(self.check("- a\n  - x\n  - y\n\n  - z\n- b\n"), (1, ["5"]))

    def test_a_numbered_list_counting_up_or_repeating_one_passes(self):
        self.assertEqual(self.check("1. a\n2. b\n3. c\n"), (0, []))
        self.assertEqual(self.check("1. a\n1. b\n1. c\n"), (0, []))
        self.assertEqual(self.check("0. a\n1. b\n"), (0, []))

    def test_a_number_that_skips_or_restarts_fails(self):
        self.assertEqual(self.check("1. a\n2. b\n4. c\n"), (1, ["3"]))
        self.assertEqual(self.check("1. a\n2. b\n1. c\n"), (1, ["3"]))

    def test_an_item_split_off_by_a_paragraph_fails(self):
        self.assertEqual(self.check("1. a\n2. b\n\nA paragraph.\n\n3. c\n"), (1, ["6"]))

    def test_a_list_that_starts_past_one_fails_at_its_first_item(self):
        self.assertEqual(self.check("Intro.\n\n3. c\n4. d\n"), (1, ["3"]))

    def test_a_heading_ends_a_list(self):
        self.assertEqual(self.check("1. a\n2. b\n## Next\n1. c\n"), (0, []))

    def test_fenced_code_horizontal_rules_and_an_ignore_comment_are_skipped(self):
        self.assertEqual(self.check("```\n- a\n- b\n\n- c\n```\n"), (0, []))
        self.assertEqual(self.check("- a\n- b\n\n---\n\n- c\n- d\n"), (0, []))
        self.assertEqual(self.check("- a\n- b\n\n<!-- md-structure: ignore -->\n- c\n- d\n"), (0, []))
        self.assertEqual(self.check("<!-- md-structure: ignore -->\n3. a\n4. b\n"), (0, []))


class Runbooks(unittest.TestCase):
    TEMPLATE = "# <Title>\n\n## Purpose\n\n## Steps\n\n### Check\n\n## Rollback\n"

    def check(self, text, name="docs/runbooks/a.md", **extra):
        tree = {name: text, "docs/runbooks/TEMPLATE.md": self.TEMPLATE, **extra}
        rc, lines = run(md.run_runbook, tree, name)
        return rc, lines

    def test_a_runbook_with_every_template_heading_passes(self):
        text = "# Restore\n\n## Purpose\n\nx\n\n## Steps\n\n### Check\n\n## Rollback\n\n## Extra\n"
        self.assertEqual(self.check(text), (0, []))

    def test_a_missing_heading_fails_and_a_placeholder_title_is_not_required(self):
        self.assertEqual(self.check("# Restore\n\n## Purpose\n\n## Steps\n\n### Check\n"), (1, ["1"]))

    def test_the_level_must_match(self):
        self.assertEqual(self.check("## Purpose\n\n## Steps\n\n## Check\n\n## Rollback\n"), (1, ["1"]))

    def test_headings_compare_without_case_or_emphasis_and_not_inside_fences(self):
        self.assertEqual(self.check("## **purpose**\n## Steps\n### Check\n## Rollback\n"), (0, []))
        self.assertEqual(self.check("## Purpose\n## Steps\n### Check\n```\n## Rollback\n```\n"), (1, ["1"]))

    def test_no_template_means_nothing_to_check_and_the_template_itself_passes(self):
        self.assertEqual(run(md.run_runbook, {"docs/runbooks/a.md": "# x\n"}, "docs/runbooks/a.md"), (0, []))
        self.assertEqual(self.check(self.TEMPLATE, name="docs/runbooks/TEMPLATE.md"), (0, []))

    def test_an_absolute_path_ends_the_search(self):
        self.assertIsNone(md.find_template("/nonexistent-md-structure/docs/runbooks/a.md", root="."))

    def test_the_nearest_template_up_the_tree_applies(self):
        sub = "docs/runbooks/sub/TEMPLATE.md"
        self.assertEqual(self.check("## Only\n", "docs/runbooks/sub/b.md", **{sub: "## Only\n"}), (0, []))
        self.assertEqual(self.check("## Only\n", "docs/runbooks/sub/c.md"), (1, ["1"] * 4))


class PreCommit(unittest.TestCase):
    @unittest.skipUnless(shutil.which("pre-commit") and shutil.which("git"), "pre-commit or git is not installed")
    def test_each_hook_fails_a_bad_file_and_passes_a_good_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            hooks_repo, work = Path(tmp) / "hooks", Path(tmp) / "work"
            for r in (hooks_repo, work):
                r.mkdir()
                subprocess.run(["git", "init", "-q"], cwd=r, check=True)
            copy_hook_repo(hooks_repo)
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
            subprocess.run(["git", "add", "."], cwd=hooks_repo, check=True)
            subprocess.run([*git, "commit", "-qm", "hooks"], cwd=hooks_repo, check=True)
            files = {"docs/runbooks/TEMPLATE.md": "## Steps\n",
                     "docs/runbooks/bad.md": "## Other\n", "docs/runbooks/good.md": "## Steps\n",
                     "badlog.md": log("2026-12-09 b", "2026-12-14 x", "2026-12-05 a"),
                     "goodlog.md": log("2026-12-09 b", "2026-12-05 a"),
                     "badlist.md": "- a\n- b\n\n- c\n", "goodlist.md": "- a\n- b\n- c\n"}
            for name, text in files.items():
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_bytes(text.encode("utf-8"))
            subprocess.run(["git", "add", "."], cwd=work, check=True)
            cases = {"changelog-date-order": ("badlog.md", "goodlog.md"),
                     "markdown-list-structure": ("badlist.md", "goodlist.md"),
                     "runbook-template-headings": ("docs/runbooks/bad.md", "docs/runbooks/good.md")}
            for hook_id, (bad, good) in cases.items():
                for name, rc in ((bad, 1), (good, 0)):
                    with self.subTest(hook=hook_id, file=name):
                        r = subprocess.run(["pre-commit", "try-repo", str(hooks_repo), hook_id, "--files", name],
                                           cwd=work, capture_output=True, text=True, timeout=300)
                        self.assertEqual(r.returncode, rc, r.stdout + r.stderr)


class Repository(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_this_repos_markdown_passes_every_structure_hook(self):
        out = subprocess.run(["git", "ls-files", "-z", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True)
        docs = [p for p in out.stdout.split("\0") if p and not SELF_EXCLUDE.search(p) and not VENDORED.search(p)]
        here, buf = os.getcwd(), io.StringIO()
        os.chdir(ROOT)
        try:
            with redirect_stdout(buf):
                rcs = [md.run_changelog(docs), md.run_lists(docs)]
                rcs.append(md.run_runbook([p for p in docs if re.search(hook("runbook-template-headings")["files"], p)]))
        finally:
            os.chdir(here)
        self.assertEqual((rcs, buf.getvalue()), ([0, 0, 0], ""))


if __name__ == "__main__":
    unittest.main()
