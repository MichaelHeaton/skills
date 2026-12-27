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
- old wording (with --body): a distinctive token or phrase the diff removed or replaced (a renamed identifier, path or
  setting, a deleted file's path, a changed quoted string, a changed limit or default) that the head still contains
  outside the changed lines. Each token is fixed in the pull request, or listed in the description under
  `## Old wording kept on purpose` as a bullet naming the token with a reason. Judging prose that does not carry
  the old token stays with the reviewer.
- ticket (with --ticket, the get_ticket JSON the coder saved just before the push): the read has `status`,
  `blocked_by`, `waits`, `waiting` and `lease`, the ticket is not held, blocked, waiting or closed, and no owner
  comment after the run's claim comment is still unanswered (an answer is a
  comment by someone else that quotes the first 40 characters of it, a direction shorter than that in a `>` line);
  every criterion
  ticked done has a comment after the claim that names it (`Criterion N`), quotes a backticked command from its
  verify step and has a fenced output block; the description names a ticket for every follow-up or later; and a
  diff that changes an approved file under docs/design/ has a `sign-off: approved` line in a comment by the
  ticket's owner.
- merge (with --review-round): HEAD contains the base, or with --behind-ok at least merges with it without a
  conflict; and with --before and --after, the merge from `before` to `after` kept every line the PR itself had
  added.

The first output line is the one the coder quotes in its evidence: `pre-push gate: PASS (...)` or
`pre-push gate: FAIL (...)`. Exit 0 pass, 1 fail, 2 bad arguments or not a git repository.

Usage:
  python3 pre_push_gate.py [--repo DIR] [--base origin/main] [--body body.md] [--ticket ticket.json [--run-id ID]]
                           [--review-round [--behind-ok] [--before SHA --after SHA]
                           [--accept-dropped PATH ...]]
Tests: python3 -m unittest scripts.tests.test_pre_push_gate -v
"""
import argparse
import json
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
KEPT_HEADING = "old wording kept on purpose"
MIN_TOKEN = 5
MAX_TOKENS = 300
MAX_HITS_SHOWN = 8
WORDISH = re.compile(r"\w[\w./-]*\w")
CAMEL = re.compile(r"[a-z][A-Z]")
QUOTED = (
    re.compile(r"(?<![\w`])`([^`\n]{3,})`(?!\w)"),
    re.compile(r'(?<![\w"])"([^"\n]{5,})"(?![\w"])'),
    re.compile(r"(?<![\w'])'([^'\n]{5,})'(?![\w'])"),
)
NUMBER_PHRASES = (
    re.compile(r"[A-Za-z_][\w-]*\s*[:=]\s*\d+(?:\.\d+)?\b"),
    re.compile(r"\b\d+(?:\.\d+)?\s*(?:seconds?|minutes?|hours?|days?|lines?|files?|bytes|KB|MB|GB|%|times|retries|"
               r"attempts|rounds|characters|chars|findings|commits)\b"),
    re.compile(r"(?i)\b(?:limit|max|min|timeout|default|cap|up to|at most|at least|after|within)\s+(?:of\s+)?"
               r"\d+(?:\.\d+)?\b"),
)
TRACKER_REF = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
DATE_TOKEN = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\S*)?$")
STOPLIST = {
    "and/or", "input/output", "read-only", "built-in", "follow-up", "up-to-date", "non-empty", "pre-existing",
    "e.g", "i.e", "etc", "yes/no", "true/false", "on/off", "client/server", "he/she",
}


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
    """The description without fenced code blocks and without its `## References` and old-wording sections."""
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
            if heading.group(2).strip().lower().rstrip(":") in ("references", KEPT_HEADING):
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


def diff_changes(repo, base):
    """What the diff removed and added: removed lines by path, added line numbers by path, deleted paths.

    Lines of a deleted file are not collected as removed text: only its path counts as an old value.
    """
    text = git(repo, "-c", "core.quotepath=false", "diff", "--no-renames", "-U0", f"{base}...HEAD")
    removed, added_at, deleted, added_text = {}, {}, [], []
    path, old_path, new_line = None, None, 0
    for line in text.split("\n"):
        if line.startswith("--- "):
            old_path = None if line[4:] == "/dev/null" else line[6:].split("\t")[0]
        elif line.startswith("+++ "):
            if line[4:] == "/dev/null":
                path = None
                if old_path:
                    deleted.append(old_path)
            else:
                path = line[6:].split("\t")[0]
        elif line.startswith("@@"):
            new_line = int(re.match(r"@@ -\S+ \+(\d+)", line).group(1))
        elif path and line.startswith("-"):
            removed.setdefault(path, []).append(line[1:])
        elif path and line.startswith("+"):
            added_at.setdefault(path, set()).add(new_line)
            added_text.append(line[1:])
            new_line += 1
    return removed, added_at, deleted, "\n".join(added_text)


def line_tokens(line):
    """The distinctive values on one removed line, in order of appearance."""
    found = []
    for pattern in QUOTED:
        found += [m.group(1).strip() for m in pattern.finditer(line)]
    for match in WORDISH.finditer(line):
        word = match.group(0)
        parts = re.split(r"[./-]", word)
        if TRACKER_REF.match(word) or DATE_TOKEN.match(word):
            continue
        if "." in word and "/" not in word and not PATH_TOKEN.match(word):
            continue
        if any(not part for part in parts) or word.replace(".", "").replace("-", "").replace("/", "").isdigit():
            continue
        if ("/" in word and all(len(part) >= 3 for part in parts)) or "_" in word or CAMEL.search(word) \
                or PATH_TOKEN.match(word) or ("-" in word and len(word) >= 8 and all(len(p) >= 2 for p in parts)):
            found.append(word)
    for pattern in NUMBER_PHRASES:
        found += [re.sub(r"\s+", " ", m.group(0)) for m in pattern.finditer(line)]
    return found


def boundary_pattern(token):
    lead = r"(?<![\w./-])" if re.match(r"\w", token) else ""
    tail = r"(?![\w-])" if re.search(r"\w$", token) else ""
    return re.compile(lead + re.escape(token) + tail)


def old_tokens(removed, deleted, added_text):
    """Tokens the diff took out and put nowhere back, deleted file paths first."""
    candidates = list(deleted)
    for path in removed:
        for line in removed[path]:
            candidates += line_tokens(line)
    tokens = []
    for token in candidates:
        if token in tokens or len(token) < MIN_TOKEN or token.lower() in STOPLIST:
            continue
        if TRACKER_REF.match(token) or DATE_TOKEN.match(token) or token.startswith("#"):
            continue
        if token in deleted or token not in added_text:
            tokens.append(token)
    return tokens[:MAX_TOKENS]


def old_wording_hits(repo, tokens, added_at):
    """{token: [(path, line, text)]} for every token the head still contains outside the changed lines."""
    if not tokens:
        return {}
    run = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-I", "-F", "-f", "-", "HEAD", "--"],
                         input="\n".join(tokens) + "\n", capture_output=True, text=True)
    if run.returncode not in (0, 1):
        raise GateError(f"git grep: {run.stderr.strip()}")
    patterns = [(token, boundary_pattern(token)) for token in tokens]
    hits = {}
    for row in run.stdout.split("\n"):
        found = re.match(r"^HEAD:(.*?):(\d+):(.*)$", row)
        if not found:
            continue
        path, number, text = found.group(1), int(found.group(2)), found.group(3)
        if number in added_at.get(path, ()):
            continue
        for token, pattern in patterns:
            if pattern.search(text):
                hits.setdefault(token, []).append((path, number, text.strip()))
    return hits


def kept_on_purpose(body):
    """The description lines under `## Old wording kept on purpose`."""
    kept, level = [], None
    for line in body.split("\n"):
        heading = re.match(r"^(#+)\s+(.*)", line)
        if heading:
            if level is not None and len(heading.group(1)) <= level:
                break
            if heading.group(2).strip().lower().rstrip(":") == KEPT_HEADING:
                level = len(heading.group(1))
            continue
        if level is not None and line.strip():
            kept.append(line)
    return kept


def has_reason(line, token):
    rest = CODE_SPAN.sub(" ", line.replace(token, " "))
    return len(re.findall(r"[A-Za-z]{2,}", rest)) >= 3


def check_old_wording(repo, base, body):
    removed, added_at, deleted, added_text = diff_changes(repo, base)
    tokens = old_tokens(removed, deleted, added_text)
    hits = old_wording_hits(repo, tokens, added_at)
    kept = kept_on_purpose(body)
    problems = []
    for token, found in hits.items():
        if any(token in line and has_reason(line, token) for line in kept):
            continue
        shown = "\n".join(f"    {path}:{number}: {text[:100]}" for path, number, text in found[:MAX_HITS_SHOWN])
        more = f"\n    and {len(found) - MAX_HITS_SHOWN} more" if len(found) > MAX_HITS_SHOWN else ""
        problems.append(f"`{token}` was removed or replaced by the diff but the head still has it outside the "
                        f"changed lines; fix each hit, or list it in the description under "
                        f"`## Old wording kept on purpose` as a bullet naming `{token}` with the reason:\n"
                        f"{shown}{more}")
    summary = f"old wording ok ({len(tokens)} old value(s) searched)"
    return (summary if not problems else "old wording failed"), problems

HOLD_STATUSES = {"closed", "backlog", "blocked", "on_hold", "hold"}
FOLLOW_UP = re.compile(r"(?i)\bfollow[- ]?ups?\b|\blater\b(?!\s+than)")
FENCE = re.compile(r"(?m)^\s*```")
APPROVED = re.compile(r"(?im)^[\s>*_-]*status:?\**\s*approved\b")
SIGN_OFF = re.compile(r"(?im)^[\s>*_-]*(?:design\s+)?sign-?off\s*:\s*\**\s*(?:approved|granted|yes)\b")
DESIGN_DIR = "docs/design/"
TICKET_FIELDS = ("status", "blocked_by", "waits", "waiting", "lease")


def claim_index(comments, run_id):
    marker = re.compile(r"(?i)^claim:.*\brun\s+" + re.escape(run_id) + r"\b")
    found = [i for i, c in enumerate(comments) if marker.search((c.get("body") or "").strip())]
    return found[-1] if found else None


def squash(text):
    unquoted = re.sub(r"(?m)^[ \t]*>+[ \t]?", "", text or "")
    return re.sub(r"\s+", " ", unquoted).strip().lower()


def answers(candidate, direction, owner):
    if (candidate.get("author") or "").lower() == owner:
        return False
    quoted = squash(direction.get("body"))[:40]
    if not quoted:
        return False
    body = candidate.get("body") or ""
    if len(squash(direction.get("body"))) >= 40:
        return quoted in squash(body)
    lines = [line for line in body.splitlines() if line.lstrip().startswith(">")]
    return bool(re.search(r"(?<!\w)" + re.escape(quoted) + r"(?!\w)", squash("\n".join(lines))))


def check_ticket(repo, base, ticket_file, run_id, body):
    ticket = json.loads(Path(ticket_file).read_text(encoding="utf-8"))
    ticket = ticket.get("ticket", ticket)
    ref = ticket.get("ref", "the ticket")
    comments = ticket.get("comments") or []
    problems = [f"{ref} has no `{field}` field, so the check cannot tell it is empty: save the whole get_ticket answer"
                for field in TICKET_FIELDS if field not in ticket]
    status = (ticket.get("status") or "").lower()
    if status in HOLD_STATUSES:
        problems.append(f"{ref} is `{status}`: a hold or close since the claim stops the push")
    waits = [w for w in ticket.get("waits") or [] if w != "pr"]
    kind = ticket.get("wait_kind")
    unexplained = ticket.get("waiting") and not ticket.get("waits") and not kind
    if waits or (kind and kind != "pr") or unexplained:
        problems.append(f"{ref} has a wait ({ticket.get('wait_note') or kind or ', '.join(waits) or 'set'}): stop")
    if ticket.get("blocked_by"):
        problems.append(f"{ref} is blocked by {', '.join(map(str, ticket['blocked_by']))}: stop")
    if ticket.get("no_access"):
        problems.append(f"{ref} cannot be read: stop")
    claim = claim_index(comments, run_id) if run_id else None
    if run_id and claim is None:
        problems.append(f"no `claim: coder, run {run_id}` comment on {ref}: re-read the ticket with get_ticket "
                        "after the claim comment is posted")
        claim = -1
    after = comments[claim + 1:] if claim is not None else comments
    owner = (ticket.get("owner") or "").lower()
    if owner:
        for i, comment in enumerate(after):
            if (comment.get("author") or "").lower() != owner:
                continue
            if not any(answers(c, comment, owner) for c in after[i + 1:]):
                problems.append(f"owner comment of {comment.get('created_at', 'unknown time')} is unanswered since "
                                f"the claim: answer it with a ticket comment that quotes its first 40 characters (a short one in a `>` line), or follow it, then stop if it says hold. "
                                f"\"{(comment.get('body') or '')[:100]}\"")
    problems += criteria_evidence(ticket, after)
    problems += bare_follow_ups(body)
    problems += design_sign_off(repo, base, comments, owner)
    return ("ticket ok" if not problems else "ticket failed"), problems


def criteria_evidence(ticket, after):
    problems = []
    for number, criterion in enumerate(ticket.get("criteria") or [], 1):
        if not criterion.get("done"):
            continue
        mention = re.compile(r"(?i)\bcriterion\s*#?%d\b" % number)
        commands = CODE_SPAN.findall(criterion.get("verify") or "")
        ok = False
        for comment in after:
            text = comment.get("body") or ""
            if not mention.search(text) or len(FENCE.findall(text)) < 2:
                continue
            if commands and not any(c in text for c in commands):
                continue
            ok = True
        if not ok:
            need = f" quoting `{commands[0]}`" if commands else ""
            problems.append(f"criterion {number} is ticked but no comment since the claim names `Criterion "
                            f"{number}`{need} with its verify step's output in a fenced block: post the evidence "
                            "first, or untick it")
    return problems


def bare_follow_ups(body):
    problems = []
    for line in checked_text(body or "").split("\n"):
        if FOLLOW_UP.search(line) and not re.search(r"\b[A-Z][A-Z0-9]+-\d+\b", line):
            problems.append(f"description defers work without a ticket: \"{line.strip()[:100]}\"; name the ticket "
                            "that tracks it, or drop the deferral")
    return problems


def design_sign_off(repo, base, comments, owner):
    touched = [p for p in changed_files(repo, base) if p.startswith(DESIGN_DIR)]
    approved = [p for p in touched if APPROVED.search(file_at(repo, base, p) or "")]
    if not approved:
        return []
    signed = any((c.get("author") or "").lower() == owner and SIGN_OFF.search(c.get("body") or "")
                 for c in comments)
    if signed:
        return []
    return ["the diff changes an approved design doc (" + ", ".join(approved) + ") and the ticket has no sign-off "
            "comment by its owner: stop and ask for it (a merge is not the sign-off)"]


def is_doc(path):
    name = Path(path).name.lower()
    return (path.startswith("docs/") or "/docs/" in path or name.endswith((".md", ".rst", ".adoc"))
            or name.startswith(("readme", "changelog")))


def conflicts_with(repo, base):
    run = subprocess.run(["git", "-C", str(repo), "merge-tree", "--write-tree", "--name-only", "--no-messages",
                          "HEAD", base], capture_output=True, text=True)
    if run.returncode not in (0, 1):
        raise GateError(f"git merge-tree: {run.stderr.strip()}")
    return lines(run.stdout)[1:] if run.returncode else []


def check_merge(repo, base, before, after, accepted, behind_ok):
    problems = []
    behind = int(git(repo, "rev-list", "--count", f"HEAD..{base}").strip())
    conflicts = conflicts_with(repo, base) if behind else []
    if conflicts:
        problems.append(f"HEAD conflicts with {base} in {', '.join(conflicts)}: merge it in with Agent Author PR "
                        "merge-main mode before this review-round push")
    elif behind and not behind_ok:
        problems.append(f"HEAD is {behind} commit(s) behind {base}: if the PR's `mergeable_state` is `behind`, the "
                        "merge train updates it, so pass --behind-ok; pass it too on a nit fix on an approved PR "
                        "that needs no merge of main; otherwise bring it up to date with Agent Author PR merge-main "
                        "mode before this review-round push")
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
    parser.add_argument("--ticket", help="the get_ticket JSON saved just before this push")
    parser.add_argument("--run-id", help="this run's session id, as in the claim comment (needs --ticket)")
    parser.add_argument("--review-round", action="store_true", help="the push updates an open PR")
    parser.add_argument("--behind-ok", action="store_true",
                        help="the PR's mergeable_state is `behind`, so the merge train brings the base in, or the push "
                             "is a nit fix on an approved PR that needs no merge of the base")
    parser.add_argument("--before", help="the PR head before main was merged in")
    parser.add_argument("--after", help="the merge commit main was merged in with")
    parser.add_argument("--accept-dropped", action="append", default=[], metavar="PATH")
    args = parser.parse_args(argv)
    if bool(args.before) != bool(args.after):
        parser.error("--before and --after go together")
    if args.run_id and not args.ticket:
        parser.error("--run-id needs --ticket")
    if (args.before or args.accept_dropped or args.behind_ok) and not args.review_round:
        parser.error("--behind-ok, --before, --after and --accept-dropped need --review-round")
    try:
        git(args.repo, "rev-parse", "--verify", "--quiet", f"{args.base}^{{commit}}")
        results = [check_lint(args.repo, args.base)]
        if args.body:
            body = Path(args.body).read_text(encoding="utf-8")
            results.append(check_description(args.repo, args.base, body))
            results.append(check_old_wording(args.repo, args.base, body))
        else:
            results.append(("description not checked (no --body)", []))
            results.append(("old wording not checked (no --body)", []))
        if args.ticket:
            body_text = Path(args.body).read_text(encoding="utf-8") if args.body else ""
            results.append(check_ticket(args.repo, args.base, args.ticket, args.run_id, body_text))
        else:
            results.append(("ticket not checked (no --ticket)", []))
        if args.review_round:
            results.append(check_merge(args.repo, args.base, args.before, args.after,
                                       set(args.accept_dropped), args.behind_ok))
    except (GateError, OSError, ValueError) as err:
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
