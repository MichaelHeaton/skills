#!/usr/bin/env python3
"""Decide the groom skill's mechanical checks from saved ticket JSON, so the model handles only what is left.

Usage: python3 scripts/groom_check.py TICKET.json [LINKED.json ...] [--repo CHECKOUT]
The first file is the ticket being groomed, the rest the tickets it links to, each as the ticket read returned it
(with or without its `ticket` wrapper). The first needs `blocked_by`, `waits`, `waiting` and `lease`, each linked
one `blocked_by`: a field that is there and empty means none, a missing one is an error. It never calls Iris.
Each line is `<verdict>\t<step>\t<detail>`.
Exit codes: 0 no step failed, 1 a step failed, 2 a file could not be read as a ticket or lacks a needed field.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PASS, FAIL, LOOK = "pass", "fail", "needs a look"
SPLIT_HINT_UNITS = 8
AT_STAKE_NAMES = {1: "access", 2: "data", 3: "merge", 4: "revert"}
AT_STAKE_PART = re.compile(r"^## At stake[ \t]*$(.*?)(?=^#{1,6} |\Z)", re.M | re.S)
AT_STAKE_LINE = re.compile(r"- (\d+) ([a-z]+):(.*)")
NOT_PATHS = {"none", "tbd", "unknown", "n/a"}
TICKET_FIELDS = ("blocked_by", "waits", "waiting", "lease")
LINKED_FIELDS = ("blocked_by",)

REPO_NAMES = ["agent-terrarium", "agentic-workspace", "ai-skills", "claude-skills", "harness-mods",
              "homelab-dispatch", "homelab-infra", "minecraft-modpack-cp-verdant", "minecraft-modpack-family",
              "minecraft-packforge", "my-workbench", "nexus-edge", "nexus-infra", "nexus-sandbox",
              "platform-bootstrap", "secret-stuff", "specterrealm-core", "workstation-devops"]
OWNERS = ["MichaelHeaton", "SpecterRealm"]
# These are also ordinary words or product names, so only a form that can only mean the repository counts.
PLAIN_WORD_REPOS = ["demo", "iris", "memory", "nexus", "skills"]

FILE_TYPES = r"(?:py|md|json|ya?ml|sh|go|toml|html|tf|js|ts|sql)"
QUOTED_PATH = re.compile(rf"`([\w.-]+(?:/[\w.-]+)+/?|[\w-][\w.-]*\.{FILE_TYPES})`")
BARE_PATH = re.compile(rf"(?<![\w/.:`-])((?:[\w.-]+/)+[\w.-]*\w\.{FILE_TYPES})(?![\w/-])")
HAND_STEP_TITLE = re.compile(r"^Hand step: .+ for ([A-Z][A-Z0-9]*-\d+)$")


class Board:
    def __init__(self, ticket, linked=()):
        self.ticket = ticket
        self.ref = ticket.get("ref", "")
        self.tickets = {t["ref"]: t for t in [*linked, ticket] if t.get("ref")}


def load(path, needed):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("ticket"), dict):
        data = data["ticket"]
    if not isinstance(data, dict) or not data.get("ref"):
        raise ValueError(f"{path}: no ticket with a ref")
    missing = ", ".join(f"`{field}`" for field in needed if field not in data)
    if missing:
        raise ValueError(f"{path}: {data['ref']} has no {missing} field, so the check cannot tell it is empty: "
                         "save the whole ticket read")
    return data


def is_closed(ticket):
    return ticket.get("status") == "closed" or ticket.get("is_open") is False


def refs(values):
    return [v if isinstance(v, str) else v.get("ref") for v in values or []]


def criteria(ticket):
    return ticket.get("criteria") or []


def has_verify(criterion):
    return bool(str(criterion.get("verify") or "").strip())


def sources(ticket):
    yield "description", ticket.get("description") or ""
    for n, c in enumerate(criteria(ticket), 1):
        yield f"criterion {n}", f"{c.get('text') or ''}\n{c.get('verify') or ''}"
    yield "permissions", "\n".join(ticket.get("permissions") or [])


def matches_the_code(board, repo):
    named = list(dict.fromkeys(p for _, text in sources(board.ticket)
                               for pattern in (QUOTED_PATH, BARE_PATH) for p in pattern.findall(text)))
    if repo is None:
        return LOOK, "no checkout given"
    if not named:
        return LOOK, "the ticket names no file"
    missing = [p for p in named
               if not (Path(repo) / p).exists() and ("/" in p or not any(Path(repo).rglob(p)))]
    if missing:
        return LOOK, f"not in the checkout (moved, renamed, to be added or stale): {', '.join(missing)}"
    return PASS, f"named files exist: {', '.join(named)}"


def blocking_edges(board):
    edges = set()
    for ref, t in board.tickets.items():
        edges.update((ref, other) for other in refs(t.get("blocks")))
        edges.update((other, ref) for other in refs(t.get("blocked_by")))
        for link in t.get("links") or []:
            source, target = link.get("source") or ref, link.get("target")
            if link.get("kind") == "blocks":
                edges.add((source, target))
            elif link.get("kind") == "blocked_by":
                edges.add((target, source))
    closed = {ref for ref, t in board.tickets.items() if is_closed(t)}
    return sorted((a, b) for a, b in edges if a and b and a not in closed and b not in closed)


def reach(start, edges, forward=True):
    chains, queue = {}, [(start, [start])]
    while queue:
        node, chain = queue.pop(0)
        for a, b in edges:
            here, there = (a, b) if forward else (b, a)
            if here == node and there not in chains:
                chains[there] = [*chain, there]
                queue.append((there, chains[there]))
    return chains


def no_loops(board, _repo):
    edges = blocking_edges(board)
    chain = {*reach(board.ref, edges), *reach(board.ref, edges, forward=False)}
    for ref in [board.ref, *sorted(chain - {board.ref})]:
        loop = reach(ref, edges).get(ref)
        if loop:
            return FAIL, f"needs a decision: {' blocks '.join(loop)}"
    unread = sorted(chain - set(board.tickets))
    if unread:
        return LOOK, f"give these linked tickets too: {', '.join(unread)}"
    return PASS, "no loop in the blocking links"


def named_repositories(ticket):
    found = {}
    for where, text in sources(ticket):
        names = [n for n in REPO_NAMES if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text)]
        names += re.findall(rf"\b(?:{'|'.join(OWNERS)})/([\w.-]*\w)", text, re.I)
        for n in PLAIN_WORD_REPOS:
            if re.search(rf"\brepo/{n}(?![\w-])|\bin {n}\b(?![-/.]\w)|(?<![\w-]){n} (?:repo|repository|pull request|PR)\b", text):
                names.append(n)
        for n in names:
            found.setdefault(n.removesuffix(".git"), set()).add(where)
    for label in ticket.get("labels") or []:
        if label.startswith("repo/"):
            found.setdefault(label.removeprefix("repo/"), set()).add("label")
    return found


def product_and_repository(board, _repo):
    if not board.ticket.get("product"):
        return FAIL, "wrong product: the ticket has no product"
    found = named_repositories(board.ticket)
    listed = "; ".join(f"{name} ({', '.join(sorted(where))})" for name, where in sorted(found.items()))
    if len(found) > 1:
        return LOOK, f"more than one repository named: {listed}"
    return PASS, f"one product; repository named: {listed or 'none'}"


def criteria_check(board, _repo):
    cs = criteria(board.ticket)
    if not cs:
        return FAIL, "missing verify step: no criterion"
    bare = [str(n) for n, c in enumerate(cs, 1) if not has_verify(c)]
    if bare:
        return FAIL, f"missing verify step: criterion {', '.join(bare)}"
    return PASS, f"{len(cs)} with a verify line"


def at_stake_problem(line):
    found = AT_STAKE_LINE.fullmatch(line)
    if not found:
        return f"not `- <number> <name>: <words> Paths: <paths>`, and `none` stands alone: {line!r}"
    number, name, rest = int(found[1]), found[2], found[3]
    if number not in AT_STAKE_NAMES:
        return f"no condition {number}: they are 1 to 4"
    if name != AT_STAKE_NAMES[number]:
        return f"condition {number} is named `{AT_STAKE_NAMES[number]}`"
    words, _, paths = rest.partition("Paths:")
    if not re.search(r"[A-Za-z]", words):
        return f"condition {number} has no words"
    if not all(re.fullmatch(r"[^\s`]+", p) and p.lower() not in NOT_PATHS for p in map(str.strip, paths.split(","))):
        return f"condition {number} has no path"
    return None


def at_stake_problems(lines):
    if not lines:
        return ["the `## At stake` part is empty"]
    if lines == ["none"]:
        return []
    return [p for p in map(at_stake_problem, lines) if p]


def at_stake(board, _repo):
    t = board.ticket
    if t.get("type") not in ("code", "bug"):
        return PASS, "does not apply: not code or bug"
    parts = AT_STAKE_PART.findall(t.get("description") or "")
    if len(parts) != 1:
        return FAIL, f"other: {'more than one' if parts else 'no'} `## At stake` part"
    lines = [line.strip() for line in parts[0].splitlines() if line.strip()]
    problems = at_stake_problems(lines)
    if problems:
        return FAIL, f"other: {'; '.join(problems)}"
    return PASS, "none" if lines == ["none"] else f"{len(lines)} condition line(s)"


def permissions(board, _repo):
    if not any(str(p).strip() for p in board.ticket.get("permissions") or []):
        return FAIL, "other: the permissions list is empty"
    return PASS, "listed"


def estimate(board, _repo):
    units = board.ticket.get("estimate_units")
    if not units:
        return FAIL, "too big: no estimate"
    if units >= SPLIT_HINT_UNITS or board.ticket.get("consider_splitting"):
        return FAIL, f"too big: {units} units, split hint {SPLIT_HINT_UNITS}"
    return PASS, f"{units} units"


def task_runbook(board, _repo):
    t = board.ticket
    if t.get("type") != "task":
        return PASS, "does not apply: not a task"
    if str(t.get("title", "")).startswith("Hand step: decide "):
        return PASS, "a decision task needs no other runbook"
    text = "\n".join(part for where, part in sources(t) if where != "permissions")
    links = " ".join(str(w.get("url", "")) + " " + str(w.get("title", "")) for w in t.get("web_links") or [])
    if re.search(r"^#+ .*runbook", text, re.M | re.I):
        return PASS, "a runbook is written"
    if re.search(r"runbook", links, re.I) or re.search(r"(?:https?://|[\w.-]+/)\S*runbook", text, re.I):
        return PASS, "a runbook is linked"
    if re.search(r"^\s*```", text, re.M):
        return LOOK, "a code block with no runbook heading: check that it is a runbook"
    if re.search(r"runbook", text, re.I):
        return LOOK, "a runbook is mentioned but neither linked nor written as commands"
    return FAIL, "needs a hand step: no runbook linked or written"


def alert_clear_check(board, _repo):
    t = board.ticket
    if t.get("type") != "alert":
        return PASS, "does not apply: not an alert"
    if any(has_verify(c) for c in criteria(t)) or re.search(r"^\s*verify:\s*\S", t.get("description") or "",
                                                            re.M | re.I):
        return PASS, "a verify line is present"
    return FAIL, "missing verify step: no line says what reading shows the alert is over"


def origin_of(ticket):
    if ticket.get("origin"):
        return ticket["origin"]
    return next((link.get("target") for link in ticket.get("links") or []
                 if link.get("kind") == "origin" and link.get("source") in (None, ticket.get("ref"))), None)


def hand_step_task(board, _repo):
    t = board.ticket
    title = str(t.get("title", ""))
    if not title.startswith("Hand step:"):
        return PASS, "does not apply: not a hand-step task"
    wrong, unsure = [], []
    match = HAND_STEP_TITLE.match(title)
    origin = origin_of(t)
    if not match:
        wrong.append("title is not `Hand step: <what> for <REF>`")
    if not origin:
        wrong.append("no origin")
    elif match and origin != match.group(1):
        wrong.append(f"origin is {origin}, the title says {match.group(1)}")
    parent = board.tickets.get(origin)
    for name in ("product", "project"):
        if t.get(name):
            continue
        if parent is None:
            unsure.append(f"no {name}: give the origin ticket to see whether it has one")
        elif parent.get(name):
            wrong.append(f"no {name}, the origin has one")
    if not t.get("assignee"):
        wrong.append("no assignee")
    if not t.get("estimate_units"):
        wrong.append("no estimate")
    no_verify = not any(has_verify(c) for c in criteria(t))
    if no_verify:
        wrong.append("no verify line")
    if wrong:
        return FAIL, f"{'missing verify step' if no_verify else 'other'}: {'; '.join(wrong + unsure)}"
    if unsure:
        return LOOK, "; ".join(unsure)
    return PASS, "title, origin, product, project, assignee, estimate and verify line"


def blocked_outside_project(board, _repo):
    upstream = reach(board.ref, blocking_edges(board), forward=False)
    project = board.ticket.get("project")
    outside, unread = [], []
    for ref in sorted(set(upstream) - {board.ref}):
        blocker = board.tickets.get(ref)
        if blocker is None:
            unread.append(ref)
        elif not project or blocker.get("project") != project:
            outside.append(ref)
    listed = f"linked blockers outside the project: {', '.join(outside) or 'none'}"
    if unread:
        return LOOK, f"{listed}; give these linked tickets too: {', '.join(unread)}"
    return PASS, listed


def work_already_carried(board, _repo):
    children = set(refs(board.ticket.get("origin_children")))
    children.update(ref for ref, t in board.tickets.items() if origin_of(t) == board.ref)
    children.update(link.get("source") for link in board.ticket.get("links") or []
                    if link.get("kind") == "origin" and link.get("target") == board.ref)
    children -= {None, board.ref}
    if children:
        return LOOK, f"tickets with this one as origin: {', '.join(sorted(children))}"
    return PASS, "no ticket has this one as origin"


STEPS = [
    ("Matches the code", matches_the_code),
    ("No loops", no_loops),
    ("Product and repository", product_and_repository),
    ("Criteria", criteria_check),
    ("At stake", at_stake),
    ("Permissions", permissions),
    ("Estimate", estimate),
    ("Task: runbook", task_runbook),
    ("Alert: clear check", alert_clear_check),
    ("Hand-step task", hand_step_task),
    ("Blocked outside the project", blocked_outside_project),
    ("Split: work already carried", work_already_carried),
]


def check(board, repo=None):
    return [(name, *run(board, repo)) for name, run in STEPS]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ticket", help="saved JSON of the ticket being groomed")
    ap.add_argument("linked", nargs="*", help="saved JSON of the tickets it links to")
    ap.add_argument("--repo", help="a checkout of the product's repository")
    a = ap.parse_args(argv)
    if a.repo and not Path(a.repo).is_dir():
        print(f"groom-check: no such checkout: {a.repo}", file=sys.stderr)
        return 2
    try:
        board = Board(load(a.ticket, TICKET_FIELDS), [load(p, LINKED_FIELDS) for p in a.linked])
    except (OSError, ValueError) as e:
        print(f"groom-check: {e}", file=sys.stderr)
        return 2
    results = check(board, a.repo)
    for name, verdict, detail in results:
        print(f"{verdict}\t{name}\t{detail}")
    return 1 if any(verdict == FAIL for _, verdict, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
