#!/usr/bin/env python3
"""Run the eval scenarios of each changed skill against the DEMO space and print pass or fail per scenario.

The QA role runs this on a skill PR after the PR reviewer approves the current head and before merge (roles/qa.md).
Scenarios are the files the repo already keeps, evals/<skill>/*.json: a JSON list of objects, each with a `name`,
the fixture data the skill would otherwise read from a tool, and `expect_*` keys. A role's scenarios,
evals/<role>/*.json, run against roles/<role>.md when there is no skills/<role>/SKILL.md, with the files its
frontmatter lists in `reads: [...]`, except routine.json, which runs against profiles/routines/<role>.md and the files
that prompt reads (ROUTINE_REFERENCES). How to add one: the
"Skill fixture runs" section of README.md. A skill takes `reads` the same way, a changed listed file selects the
skills and roles that list it, and a printed `## At stake` part that is
not in the format of rules/at-stake.md fails the run.

Usage:
  python3 scripts/skill_fixtures.py --pr MichaelHeaton/skills#84      changed skills of a PR (read with gh api)
  python3 scripts/skill_fixtures.py skills/morning/SKILL.md evals/...  changed paths given directly
  python3 scripts/skill_fixtures.py --skill morning                    one skill by name
Options: --runner CMD (default: DEFAULT_RUNNER below), --runs N (default 3, since single runs mislead; a scenario
passes only if every run passes), --timeout SECONDS per run (default 600), --dry-run (print each prompt, run nothing).

The runner gets the prompt on stdin and prints the skill's output on stdout. The default runner is `claude -p` with
no built-in tools and no MCP servers, so a run cannot reach Iris or any other live system whatever the skill text
says; the fixture stands in for every tool read. A runner given with --runner must be just as closed; the prompt
still fences any Iris read or write to the DEMO space, but that is a request to the model, not a guard.

Exit codes: 0 every scenario passed, 1 a scenario failed, 2 bad arguments or a failed PR read, 3 nothing failed but
a changed skill has no fixtures (not a pass: the verdict names it).
"""
import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from groom_check import at_stake_problems  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PATH_SKILL = re.compile(r"^(?:skills|evals)/([^/]+)/")
PATH_ROLE = re.compile(r"^roles/([^/]+)\.md$")
PR_REF = re.compile(r"^([\w.-]+)/([\w.-]+)#(\d+)$")
READS = re.compile(r"^reads: \[([^\]]*)\]$", re.M)
RESULT_LINE = re.compile(r"^RESULT:\s*(\{.*\})\s*$", re.M)
AT_STAKE_HEADING = re.compile(r"#{1,6} At stake")
CONDITION_START = re.compile(r"- \d+ ")
DEFAULT_RUNNER = "claude -p --tools '' --strict-mcp-config"
DEFAULT_RUNS = 3
ROUTINE_FIXTURE = "routine.json"
ROUTINE_REFERENCES = {
    "coder": tuple(f"roles/coder-reference/{name}.md"
                   for name in ("open-pull-request", "merge-main", "unusual-patch", "pr-description", "tdd"))
             + ("rules/hand-steps.md",),
    "pr-reviewer": ("roles/pr-reviewer-reference/finding-tickets.md",),
}

PROMPT = """You are running the skill below on a test fixture. This is a fixture run, not real work.

Rules for this run:
- You have no tools in this run. The fixture JSON below is the only data.
- Iris: any ticket you would read or write is in the DEMO space (refs that start with DEMO-). Never touch another
  space; describe the ticket you would file instead of claiming a write.
- Write nothing outside Iris DEMO: no mail, no messages, no pull requests, no files outside this run.
- The fixture JSON below stands in for the tool reads it names (report rows, a report error, attachment text,
  upload results, versions). Use those values as the tool results and do not call the live tool for them.
- Print the output the skill would produce for this request.

Request: {request}

Fixture:
{fixture}
{result_rule}
--- SKILL.md ---
{skill}"""

RESULT_RULE = "\nEnd your answer with one line: `RESULT: ` then a JSON object with exactly these keys: {keys}.\n"


def skills_from_paths(paths, root=ROOT):
    routines = {path: name for name in (d.name for d in (root / "evals").glob("*"))
                if (root / "evals" / name / ROUTINE_FIXTURE).is_file() for path in routine_paths(name)}
    readers = {}
    for d in (root / "evals").glob("*"):
        source = source_file(d.name, root)
        if source and any(f.name != ROUTINE_FIXTURE for f in fixture_files(d.name, root)):
            for rel in reads_of(source.read_text(encoding="utf-8")):
                readers.setdefault(rel, []).append(d.name)
    names = []
    for p in paths:
        m = PATH_SKILL.match(p)
        r = PATH_ROLE.match(p)
        role = r.group(1) if r and (root / "evals" / r.group(1)).is_dir() else None
        for name in (m.group(1) if m else role or routines.get(p), *sorted(readers.get(p, ()))):
            if name and name not in names:
                names.append(name)
    return names


def routine_paths(name):
    return (f"profiles/routines/{name}.md", *ROUTINE_REFERENCES.get(name, ()))


def source_files(skill, fixture, root=ROOT):
    """The files whose text one fixture file runs against, or [] when any of them is missing."""
    if fixture == ROUTINE_FIXTURE:
        paths = [root / p for p in routine_paths(skill)]
    else:
        paths = [source_file(skill, root)]
    return paths if all(p and p.is_file() for p in paths) else []


def source_file(skill, root=ROOT):
    """The text a scenario runs against: skills/<name>/SKILL.md, else roles/<name>.md, else None."""
    for path in (root / "skills" / skill / "SKILL.md", root / "roles" / f"{skill}.md"):
        if path.is_file():
            return path
    return None


def reads_of(text):
    front = text.split("\n---\n", 1)[0] if text.startswith("---\n") else ""
    listed = READS.search(front)
    return [r.strip() for r in listed.group(1).split(",") if r.strip()] if listed else []


def loaded_text(path, root=ROOT):
    text = path.read_text(encoding="utf-8")
    parts = [text]
    # A fixture run has no tool to open a listed file, so its text goes in.
    for rel in reads_of(text):
        parts.append(f"--- {rel} ---\n{(root / rel).read_text(encoding='utf-8')}")
    return "\n".join(parts)


def pr_paths(ref):
    """Changed file paths of owner/repo#n, read page by page with gh api."""
    m = PR_REF.match(ref)
    if not m:
        raise ValueError(f"--pr must be owner/repo#number, got {ref!r}")
    owner, repo, number = m.groups()
    paths, page = [], 1
    while True:
        out = subprocess.run(
            ["gh", "api", f"repos/{owner}/{repo}/pulls/{number}/files?per_page=100&page={page}",
             "--jq", ".[].filename"],
            capture_output=True, text=True, check=True,
        ).stdout.split()
        paths += out
        if len(out) < 100:
            return paths
        page += 1


def fixture_files(skill, root=ROOT):
    d = root / "evals" / skill
    return sorted(d.glob("*.json")) if d.is_dir() else []


def expectations(scenario):
    return {k: v for k, v in scenario.items() if k.startswith("expect_")}


def is_text_check(key):
    return key == "expect_lines" or key.endswith(("_has", "_lacks", "_max_words"))


def as_list(value):
    """A text check's value: a single string counts as a one-item list, never as its characters."""
    return [value] if isinstance(value, str) else list(value)


def result_keys(scenario):
    """Keys the RESULT line must carry: every expect_<key> that is not a text check, whatever its value's type."""
    return [k[len("expect_"):] for k in expectations(scenario) if not is_text_check(k)]


def build_prompt(skill_text, scenario):
    fixture = {k: v for k, v in scenario.items() if k != "name" and not k.startswith("expect_") and k != "prompt"}
    keys = result_keys(scenario)
    return PROMPT.format(
        request=scenario.get("prompt", "Run the skill on the fixture."),
        fixture=json.dumps(fixture, indent=2, ensure_ascii=False),
        result_rule=RESULT_RULE.format(keys=", ".join(keys)) if keys else "",
        skill=skill_text,
    )


def printed_at_stake_parts(output):
    lines = [l.strip() for l in output.splitlines()]
    for at, line in enumerate(lines):
        if not AT_STAKE_HEADING.fullmatch(line):
            continue
        part, gap = [], False
        for after in lines[at + 1:]:
            if not after:
                gap = True
            elif not part and after.startswith("```"):
                continue
            elif after.startswith(("#", "```", "---", "RESULT:")) or (part and gap and not CONDITION_START.match(after)):
                break
            else:
                part.append(after)
                gap = False
        yield part


def grade(scenario, output):
    """Reasons the output fails the scenario's expectations; empty means pass."""
    exp = expectations(scenario)
    if not any(not k.endswith(("_lacks", "_max_words")) and (not is_text_check(k) or as_list(v))
               for k, v in exp.items()):
        return ["scenario has no expect_* key that output must match (only empty lists, _lacks or _max_words keys), "
                "so empty output would pass it"]
    reasons = [f"At stake: {p}" for part in printed_at_stake_parts(output) for p in at_stake_problems(part)]
    lines = [l.strip() for l in output.splitlines()]
    at = 0
    for want in as_list(exp.get("expect_lines", [])):
        try:
            at = lines.index(want.strip(), at) + 1
        except ValueError:
            reasons.append(f"missing line (in order): {want}")
    for key, values in exp.items():
        if key.endswith("_has"):
            reasons += [f"{key}: missing {v!r}" for v in as_list(values) if v not in output]
        elif key.endswith("_lacks"):
            reasons += [f"{key}: found {v!r}" for v in as_list(values) if v in output]
        elif key.endswith("_max_words"):
            words = len(RESULT_LINE.sub("", output).split())
            if words > values:
                reasons.append(f"{key}: {words} words, at most {values}")
    keys = result_keys(scenario)
    if keys:
        found = RESULT_LINE.findall(output)
        try:
            result = json.loads(found[-1]) if found else None
        except json.JSONDecodeError:
            result = None
        if not isinstance(result, dict):
            reasons.append("no RESULT: line with a JSON object")
        else:
            for k in keys:
                if result.get(k) != exp[f"expect_{k}"]:
                    reasons.append(f"{k}: expected {exp[f'expect_{k}']!r}, got {result.get(k)!r}")
    return reasons


def run_once(runner, prompt, timeout):
    """(output, reasons) for one runner call; a runner error is a failure, never a pass."""
    try:
        done = subprocess.run(shlex.split(runner), input=prompt, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "", [f"runner did not finish: {e}"]
    if done.returncode != 0:
        return done.stdout, [f"runner exit {done.returncode}: {done.stderr.strip()[-500:]}"]
    return done.stdout, None


def run(skills, runner=DEFAULT_RUNNER, runs=DEFAULT_RUNS, timeout=600, dry_run=False, root=ROOT, out=sys.stdout):
    passed = failed = 0
    no_fixtures = []
    for skill in skills:
        files = fixture_files(skill, root)
        if not files:
            print(f"NO FIXTURES {skill}: no evals/{skill}/*.json", file=out)
            no_fixtures.append(skill)
            continue
        for f in files:
            label = f"{skill}/{f.name}"
            sources = source_files(skill, f.name, root)
            if not sources:
                wanted = (", ".join(routine_paths(skill)) if f.name == ROUTINE_FIXTURE
                          else f"skills/{skill}/SKILL.md or roles/{skill}.md")
                print(f"FAIL {label}: missing source file, needs {wanted}", file=out)
                failed += 1
                continue
            skill_text = "\n".join(loaded_text(p, root) for p in sources)
            for scenario in json.loads(f.read_text(encoding="utf-8")):
                prompt = build_prompt(skill_text, scenario)
                name = scenario.get("name", "(unnamed)")
                if dry_run:
                    print(f"DRY RUN {label}: {name}\n{prompt}\n", file=out)
                    continue
                reasons, output = [], ""
                for i in range(runs):
                    output, err = run_once(runner, prompt, timeout)
                    got = err if err is not None else grade(scenario, output)
                    reasons += [f"run {i + 1}: {r}" if runs > 1 else r for r in got]
                print(f"{'FAIL' if reasons else 'PASS'} {label}: {name}", file=out)
                for r in reasons:
                    print(f"  reason: {r}", file=out)
                for line in output.rstrip().splitlines():
                    print(f"  | {line}", file=out)
                failed += bool(reasons)
                passed += not reasons
    tail = f", no fixtures: {', '.join(no_fixtures)}" if no_fixtures else ""
    print(f"skill-fixtures: {passed} passed, {failed} failed{tail}", file=out)
    return 1 if failed else 3 if no_fixtures else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", help="changed paths (skills/<name>/..., evals/<name>/..., roles/<name>.md or a routine's files)")
    ap.add_argument("--pr", help="owner/repo#number: read its changed paths with gh api")
    ap.add_argument("--skill", action="append", default=[], help="a skill name (repeatable)")
    ap.add_argument("--runner", default=DEFAULT_RUNNER)
    ap.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.runs < 1:
        ap.error("--runs must be at least 1")
    paths = list(a.paths)
    if a.pr:
        try:
            paths += pr_paths(a.pr)
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            print(f"skill-fixtures: could not read the PR's changed paths: {e}", file=sys.stderr)
            return 2
    skills = list(dict.fromkeys(a.skill + skills_from_paths(paths)))
    if not skills:
        print("skill-fixtures: no changed skills")
        return 0
    return run(skills, a.runner, a.runs, a.timeout, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
