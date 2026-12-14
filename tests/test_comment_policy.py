"""The comment policy lives in one file, skills/comment-check/policy.md, and everything else points at it.

The coder and the PR reviewer (routine prompts and roles) and the comment-check skill name the file. No other
instruction file copies its text: any run of COPY_WORDS words from the policy found elsewhere fails, so a rule
changed in the policy cannot drift from a stale copy. Every rule on its Delete list is mapped, in the rule map of
docs/decisions/comment-lint-hooks.md, to a hook in .pre-commit-hooks.yaml or a label of that record's judgement list.
Run: python3 -m unittest tests.test_comment_policy -v
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "skills" / "comment-check" / "policy.md"
POLICY_REF = "skills/comment-check/policy.md"
DECISION = ROOT / "docs" / "decisions" / "comment-lint-hooks.md"
HOOKS = ROOT / ".pre-commit-hooks.yaml"
COPY_WORDS = 8
DOC_REFERENCE_HOOKS = ("doc-paths-exist", "doc-make-targets-exist", "check-scripts-wired-in")
MARKDOWN_STRUCTURE_HOOKS = ("changelog-date-order", "markdown-list-structure", "runbook-template-headings")
PYTHON_LINT_HOOKS = ("ruff-python-lint",)
READERS = ("profiles/routines/coder.md", "roles/coder.md", "profiles/routines/pr-reviewer.md", "roles/pr-reviewer.md")


def runs(text, n=COPY_WORDS):
    """Every run of n consecutive words, lowercased, with markup and punctuation dropped."""
    words = re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def copies(policy_text, other_text):
    return sorted(runs(policy_text) & runs(other_text))


def instruction_files():
    """Every file an agent or a person reads as instructions or docs, except the policy itself."""
    found = [*ROOT.glob("*.md"), *ROOT.glob("skills/**/*.md"), *ROOT.glob("roles/**/*.md"),
             *ROOT.glob("rules/**/*.md"), *ROOT.glob("profiles/**/*.md"), *ROOT.glob("docs/**/*.md"),
             ROOT / ".pre-commit-hooks.yaml"]
    return sorted(p for p in found if p.resolve() != POLICY.resolve())


def section(text, heading):
    m = re.search(rf"(?ms)^{re.escape(heading)}\n(.*?)(?=^## |\Z)", text)
    return m.group(1) if m else ""


def delete_rules(policy_text):
    return [b.replace("**", "").strip() for b in re.findall(r"(?m)^- (.+)$", section(policy_text, "## Delete"))]


def rule_map(decision_text):
    rows = {}
    for line in section(decision_text, "## Rule map").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) != 3 or cells[0] in ("Delete rule", "---"):
            continue
        labels = [] if cells[2] == "—" else [label.strip() for label in cells[2].split(",")]
        rows[cells[0]] = (re.findall(r"`([^`]+)`", cells[1]), labels)
    return rows


def judgement_labels(decision_text):
    return re.findall(r"(?m)^- \*\*([^*]+)\*\*:", section(decision_text, "## Judgement, not lint"))


def unmapped(policy_text, decision_text, hook_ids):
    rows, labels, problems = rule_map(decision_text), judgement_labels(decision_text), []
    rules = delete_rules(policy_text)
    for rule in rules:
        matches = [prefix for prefix in rows if rule.startswith(prefix)]
        if len(matches) != 1:
            problems.append(f"Delete rule has {len(matches)} rows: {rule[:60]}")
    for prefix, (hooks, judged) in rows.items():
        if not any(rule.startswith(prefix) for rule in rules):
            problems.append(f"row names no Delete rule: {prefix}")
        if not hooks and not judged:
            problems.append(f"row maps to nothing: {prefix}")
        problems += [f"{prefix}: no hook {h}" for h in hooks if h not in hook_ids]
        problems += [f"{prefix}: no judgement label {j}" for j in judged if j not in labels]
    return problems


class RuleMap(unittest.TestCase):
    def setUp(self):
        self.policy = POLICY.read_text(encoding="utf-8")
        self.decision = DECISION.read_text(encoding="utf-8")
        self.hook_ids = [h for h in re.findall(r"(?m)^- id: (\S+)$", HOOKS.read_text(encoding="utf-8"))
                         if h not in DOC_REFERENCE_HOOKS + MARKDOWN_STRUCTURE_HOOKS + PYTHON_LINT_HOOKS]

    def test_every_delete_rule_maps_to_a_hook_or_a_judgement(self):
        self.assertTrue(delete_rules(self.policy))
        self.assertEqual(unmapped(self.policy, self.decision, self.hook_ids), [])

    def test_every_hook_is_on_the_rule_map_or_reads_markdown_text(self):
        mapped = {h for hooks, _ in rule_map(self.decision).values() for h in hooks}
        self.assertEqual(sorted(set(self.hook_ids) - mapped), ["no-literal-newline-in-markdown"])

    def test_every_judgement_item_has_a_label_and_an_example(self):
        items = re.findall(r"(?m)^- (.*(?:\n  .*)*)", section(self.decision, "## Judgement, not lint"))
        self.assertTrue(items)
        for item in items:
            with self.subTest(item=item[:40]):
                self.assertRegex(item, r"^\*\*[^*]+\*\*:")
                self.assertIn("Example:", item)

    def test_a_removed_row_fails(self):
        row = next(line for line in self.decision.splitlines() if line.startswith("| Stale comments |"))
        broken = self.decision.replace(row + "\n", "")
        self.assertIn("Delete rule has 0 rows: Stale comments", "\n".join(unmapped(self.policy, broken, self.hook_ids)))

    def test_a_new_delete_rule_without_a_row_fails(self):
        policy = self.policy.replace("## Delete\n\n", "## Delete\n\n- Emoji in comments.\n", 1)
        self.assertIn("Delete rule has 0 rows: Emoji in comments.", unmapped(policy, self.decision, self.hook_ids))

    def test_an_unknown_hook_or_label_fails(self):
        broken = self.decision.replace("`no-todo-comments` | — |", "`no-todo-lint` | stale-ish |")
        problems = unmapped(self.policy, broken, self.hook_ids)
        self.assertIn("TODOs: no hook no-todo-lint", problems)
        self.assertIn("TODOs: no judgement label stale-ish", problems)


class Policy(unittest.TestCase):
    def test_has_keep_delete_and_move_sections(self):
        text = POLICY.read_text(encoding="utf-8")
        for heading in ("## Keep", "## Delete", "## Move"):
            with self.subTest(heading=heading):
                self.assertRegex(text, rf"(?m)^{heading}$")

    def test_comment_check_skill_points_at_the_policy(self):
        self.assertIn("[policy.md](policy.md)", (ROOT / "skills" / "comment-check" / "SKILL.md").read_text())

    def test_coder_and_reviewer_name_the_policy_file(self):
        for name in READERS:
            with self.subTest(file=name):
                self.assertIn(POLICY_REF, (ROOT / name).read_text(encoding="utf-8"))


class NoCopies(unittest.TestCase):
    def test_no_other_file_copies_the_policy(self):
        policy = POLICY.read_text(encoding="utf-8")
        found = {}
        for path in instruction_files():
            hit = copies(policy, path.read_text(encoding="utf-8"))
            if hit:
                found[str(path.relative_to(ROOT))] = hit[:3]
        self.assertEqual(found, {})

    def test_a_seeded_copy_is_caught(self):
        policy = POLICY.read_text(encoding="utf-8")
        line = next(l for l in policy.splitlines() if l.startswith("- ") and len(l.split()) > COPY_WORDS + 2)
        seeded = f"# Some skill\n\nUnrelated text first.\n\n{line.upper()}\n"
        self.assertTrue(copies(policy, seeded))

    def test_unrelated_text_and_short_overlaps_pass(self):
        policy = POLICY.read_text(encoding="utf-8")
        self.assertEqual(copies(policy, "Each comment earns its place. Read the policy file first, every run."), [])


if __name__ == "__main__":
    unittest.main()
