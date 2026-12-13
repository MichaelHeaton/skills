#!/usr/bin/env python3
"""The coder's pre-push gate: run before every Agent Author PR call, in the clone of the target repository.

It refuses the push (exit 1) and prints what to fix when any of these fail:

- lint: `pre-commit run --from-ref <base> --to-ref HEAD`, the whole of every changed file, when the repository has
  a `.pre-commit-config.yaml`. Every hit in a touched file is the PR's to fix, old ones included.
- description (with --body): the pull request description rebuilt from the final diff must agree with it. Every
  file path it names is in the diff, every test name it names is added in the diff, every API version it names
  is the version of an openapi.yaml or service.yaml the diff changes, as it stands at HEAD, and a `No doc impact:`
  line is refused when docs changed. Spec files the diff leaves alone are not compared, so other services in the
  repository never fail it. Fenced code blocks and a `## References` section are not checked, so unchanged files
  can be named there.
- merge (with --review-round): HEAD contains the base, and with --before and --after, the merge from `before` to
  `after` kept every line the PR itself had added.

The first output line is the one the coder quotes in its evidence: `pre-push gate: PASS (...)` or
`pre-push gate: FAIL (...)`. Exit 0 pass, 1 fail, 2 bad arguments or not a git repository.

Usage:
  python3 pre_push_gate.py [--repo DIR] [--base origin/main] [--body body.md]
                           [--review-round [--before SHA --after SHA] [--accept-dropped PATH ...]]
Tests: python3 -m unittest scripts.tests.test_pre_push_gate -v
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PATH_EXTENSIONS = (
    "bash cfg conf css go hcl html ini j2 java js json jsx kt lua md mjs py rb rs rst sh snbt sql tf tfvars tmpl toml "
    "ts tsx txt yaml yml zs zsh"
).split()
PATH_TOKEN = re.compile(r"^[\w.\-/]+\.(?:%s)$" % "|".join(PATH_EXTENSIONS))
TEST_TOKEN = re.compile(r"^test_\w+$")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
LINK_TARGET = re.compile(r"\]\(([^)\s]+)\)")
VERSION_NAMED = re.compile(
    r"(?i)\b(?:api|openapi|service)(?:\.yaml)?\s+(?:version\s+)?(?:is\s+|to\s+|at\s+|now\s+)?`?v?(\d+\.\d+\.\d+)`?"
    r"|\bversion\s+`?v?(\d+\.\d+\.\d+)`?"
)
VERSION_FROM = re.compile(r"(?i)\bfrom\s+`?v?(\d+\.\d+\.\d+)`?\s+to\b")
NO_DOC_IMPACT = re.compile(r"(?im)^[\s>*_-]*No doc impact:")
SPEC_FILES = ("openapi.yaml", "service.yaml")


class GateError(Exception):
    pass


def git(repo, *args):
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if run.returncode != 0:
        raise GateError(f"git {' '.join(args)}: {run.stderr.strip()}")
    return run.stdout


def lines(text):
    return [line for line in text.split("\n") if line]


def changed_files(repo, base, head="HEAD"):
    return lines(git(repo, "diff", "--name-only", "--no-renames", f"{base}...{head}"))


def added_lines(repo, base, head="HEAD", path=None):
    args = ["diff", "--no-renames", "-U0", f"{base}...{head}"] + (["--", path] if path else [])
    return [l[1:] for l in git(repo, *args).split("\n") if l.startswith("+") and not l.startswith("+++")]


def file_at(repo, rev, path):
    run = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{path}"], capture_output=True, text=True)
    return run.stdout if run.returncode == 0 else None


def tracked_files(repo, rev="HEAD"):
    return lines(git(repo, "ls-tree", "-r", "--name-only", rev))


def pre_commit_command():
    override = os.environ.get("PRE_PUSH_GATE_PRE_COMMIT")
    if override:
        return override.split()
    exe = shutil.which("pre-commit")
    if exe:
        return [exe]
    probe = subprocess.run([sys.executable, "-c", "import pre_commit"], capture_output=True)
    return [sys.executable, "-m", "pre_commit"] if probe.returncode == 0 else None


def check_lint(repo, base):
    if not (Path(repo) / ".pre-commit-config.yaml").is_file():
        return "lint skipped (no .pre-commit-config.yaml)", []
    command = pre_commit_command()
    if command is None:
        return "lint not run", ["pre-commit is not installed: `python3 -m pip install --user pre-commit`, then rerun"]
    full = [*command, "run", "--from-ref", base, "--to-ref", "HEAD", "--show-diff-on-failure"]
    run = subprocess.run(full, cwd=repo, capture_output=True, text=True)
    if run.returncode == 0:
        return "lint ok", []
    report = (run.stdout + run.stderr).rstrip()
    return "lint failed", [
        f"`{' '.join(full[len(command):])}` failed. Fix every hit in the changed files, old ones included: a "
        f"touched file is the PR's to clean.\n{report}"
    ]


def checked_text(body):
    """The description without fenced code blocks and without a `## References` section."""
    kept, fenced, skip_level = [], False, None
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        heading = re.match(r"^(#+)\s+(.*)", line)
        if heading:
            level = len(heading.group(1))
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if heading.group(2).strip().lower() == "references":
                skip_level = level
                continue
        if skip_level is None:
            kept.append(line)
    return "\n".join(kept)


def named_tokens(text):
    tokens = CODE_SPAN.findall(text) + LINK_TARGET.findall(text)
    out = []
    for token in tokens:
        token = re.sub(r":\d+(?:-\d+)?$", "", token.strip()).removeprefix("./")
        token = re.sub(r"#.*$", "", token)
        if token and ".." not in token and token not in out:
            out.append(token)
    return out


def spec_versions(repo, paths):
    versions = {}
    for path in paths:
        if Path(path).name in SPEC_FILES:
            text = file_at(repo, "HEAD", path) or ""
            found = re.findall(r"(?m)^\s*version:\s*['\"]?v?(\d+\.\d+\.\d+)['\"]?\s*$", text)
            versions[path] = set(found)
    return versions


def check_description(repo, base, body):
    problems = []
    text = checked_text(body)
    diff = changed_files(repo, base)
    diff_names = {Path(p).name for p in diff}
    at_head = set(tracked_files(repo))
    added = "\n".join(added_lines(repo, base))
    for token in named_tokens(text):
        if token.startswith(("http://", "https://")):
            continue
        if PATH_TOKEN.match(token) or token in at_head:
            in_diff = token in diff if "/" in token else (token in diff or token in diff_names)
            if not in_diff:
                where = "is not in the diff" if token in at_head or token in diff_names else "is not at HEAD"
                problems.append(f"description names `{token}`, which {where}; drop it, or move it under "
                                "`## References` if it is named as unchanged context")
        elif TEST_TOKEN.match(token) and not re.search(r"\b%s\b" % re.escape(token), added):
            problems.append(f"description names test `{token}`, which the diff does not add")
    versions = spec_versions(repo, [p for p in diff if p in at_head])
    if versions:
        stated_old = set(VERSION_FROM.findall(text))
        for match in VERSION_NAMED.finditer(text):
            named = match.group(1) or match.group(2)
            if named in stated_old or any(named in found for found in versions.values()):
                continue
            have = ", ".join(f"{p} has {', '.join(sorted(found)) or 'no version'}"
                             for p, found in sorted(versions.items()))
            problems.append(f"description names API version {named}, but no spec file the diff changes has it: "
                            f"at HEAD {have}")
    if NO_DOC_IMPACT.search(text):
        docs = [p for p in diff if is_doc(p)]
        if docs:
            problems.append("description says `No doc impact:` but the diff changes docs: " + ", ".join(docs))
    return ("description ok" if not problems else "description failed"), problems


def is_doc(path):
    name = Path(path).name.lower()
    return (path.startswith("docs/") or "/docs/" in path or name.endswith((".md", ".rst", ".adoc"))
            or name.startswith(("readme", "changelog")))


def check_merge(repo, base, before, after, accepted):
    problems = []
    behind = int(git(repo, "rev-list", "--count", f"HEAD..{base}").strip())
    if behind:
        problems.append(f"HEAD is {behind} commit(s) behind {base}: bring the PR up to date with Agent Author PR "
                        "merge-main mode before this review-round push")
    if before and after:
        mb = git(repo, "merge-base", before, base).strip()
        for path in changed_files(repo, mb, before):
            if path in accepted or file_at(repo, before, path) is None:
                continue
            content = file_at(repo, after, path)
            if content is None:
                problems.append(f"the merge deleted `{path}`, which the PR changed")
                continue
            kept = set(l.strip() for l in content.split("\n"))
            lost = [l for l in added_lines(repo, mb, before, path) if l.strip() and l.strip() not in kept]
            if lost:
                sample = "\n".join(f"    {l}" for l in lost[:5])
                problems.append(f"the merge dropped {len(lost)} line(s) the PR added to `{path}`; resolve it again "
                                f"keeping them, or pass --accept-dropped {path} and say why in the description:\n"
                                f"{sample}")
    return ("merge ok" if not problems else "merge failed"), problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--body", help="the full pull request description this push sends")
    parser.add_argument("--review-round", action="store_true", help="the push updates an open PR")
    parser.add_argument("--before", help="the PR head before main was merged in")
    parser.add_argument("--after", help="the merge commit main was merged in with")
    parser.add_argument("--accept-dropped", action="append", default=[], metavar="PATH")
    args = parser.parse_args(argv)
    if bool(args.before) != bool(args.after):
        parser.error("--before and --after go together")
    if (args.before or args.accept_dropped) and not args.review_round:
        parser.error("--before, --after and --accept-dropped need --review-round")
    try:
        git(args.repo, "rev-parse", "--verify", "--quiet", f"{args.base}^{{commit}}")
        results = [check_lint(args.repo, args.base)]
        if args.body:
            results.append(check_description(args.repo, args.base, Path(args.body).read_text(encoding="utf-8")))
        else:
            results.append(("description not checked (no --body)", []))
        if args.review_round:
            results.append(check_merge(args.repo, args.base, args.before, args.after, set(args.accept_dropped)))
    except (GateError, OSError) as err:
        print(f"pre-push gate: ERROR ({err})")
        return 2
    problems = [p for _, found in results for p in found]
    verdict = "FAIL" if problems else "PASS"
    print(f"pre-push gate: {verdict} ({'; '.join(summary for summary, _ in results)})")
    for problem in problems:
        print(f"- {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
