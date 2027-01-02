#!/usr/bin/env python3
"""Counts what slowed or repeated in the pull requests merged since a day, the same way every retro.

    python3 pr_figures.py --since 2026-12-26 owner/repo [owner/repo ...]

Needs the gh command, signed in. Prints JSON. Findings are read from the rows of the PR reviewer's findings table.
"""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median

QUERY = """query($q:String!,$endCursor:String){search(query:$q,type:ISSUE,first:25,after:$endCursor){
issueCount pageInfo{hasNextPage endCursor} nodes{... on PullRequest{number url createdAt mergedAt author{login}
reviews(first:100){totalCount nodes{state submittedAt body}}
timelineItems(first:100,itemTypes:[LABELED_EVENT]){nodes{... on LabeledEvent{createdAt label{name}}}}}}}}"""

ROW = re.compile(r"^\|\s*(?P<mark>[^|]+)\|(?P<finding>(?:\\.|[^|\\])*)")
# Without backticks, only the fix-at tells a class from other bracketed text.
CLASS = re.compile(r"`\[([a-z-]+)\]`|\[([a-z-]+)\s*/\s*(?:linter|coder-hook|rule|grooming|none)\]")
SEVERITIES = ("Important", "Practice", "Nit", "Pre-existing")
CAUSE = re.compile(r"prevent:\s*([A-Z][A-Z\d]*-\d+)(\s*\(new\))?")
LONG_WAIT = 4


def fetch(repo, since):
    out = subprocess.run(
        ["gh", "api", "graphql", "--paginate", "-f", f"query={QUERY}", "-f", f"q=repo:{repo} is:pr merged:>={since}",
         "--jq", ".data.search | {total: .issueCount, nodes: .nodes}"],
        check=True, capture_output=True, text=True).stdout
    pages = [json.loads(line) for line in out.splitlines()]
    prs = [pr for page in pages for pr in page["nodes"]]
    if pages and pages[0]["total"] != len(prs):
        print(f"{repo}: read {len(prs)} of {pages[0]['total']} pull requests (a search gives 1000 at most)",
              file=sys.stderr)
    for pr in prs:
        read, total = len(pr["reviews"]["nodes"]), pr["reviews"]["totalCount"]
        if total > read:
            print(f"{pr['url']}: read {read} of {total} reviews", file=sys.stderr)
    return prs


def hours(a, b):
    when = [datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (a, b)]
    return (when[1] - when[0]).total_seconds() / 3600


def findings(body):
    for line in body.splitlines():
        row = ROW.match(line)
        # The reviewer lists a fixed finding again with another mark, so counting it would count the finding twice.
        severity = row and next((s for s in SEVERITIES if s in row["mark"]), None)
        if severity:
            text = row["finding"].strip()
            found = CLASS.findall(text)
            cause = CAUSE.search(text)
            yield severity, "".join(found[-1]) if found else None, cause and cause[1], bool(cause and cause[2]), text


def spread(values):
    return {"median_hours": round(median(values), 1), f"over_{LONG_WAIT}h": sum(v > LONG_WAIT for v in values),
            "total_hours": round(sum(values))} if values else None


def figures(prs, accept_label="risk-accepted"):
    waits = defaultdict(list)
    classes, important, causes, new = defaultdict(set), defaultdict(set), defaultdict(set), set()
    back, slowest, unread = Counter(), [], set()
    for pr in prs:
        url, reviews = pr["url"], sorted((r for r in pr["reviews"]["nodes"] if r["submittedAt"]),
                                         key=lambda r: r["submittedAt"])
        back[sum(r["state"] == "CHANGES_REQUESTED" for r in reviews)] += 1
        for review in reviews:
            for severity, cls, cause, is_new, text in findings(review["body"]):
                if not cls:
                    unread.add((url, text))
                else:
                    classes[cls].add(url)
                    if severity == "Important":
                        important[cls].add(url)
                if cause:
                    causes[cause].add(url)
                    if is_new:
                        new.add(cause)
        open_hours = hours(pr["createdAt"], pr["mergedAt"])
        waits["open_to_merge"].append(open_hours)
        slowest.append((round(open_hours, 1), url))
        if reviews:
            waits["open_to_first_review"].append(max(0, hours(pr["createdAt"], reviews[0]["submittedAt"])))
        approved = [r["submittedAt"] for r in reviews if r["state"] in ("APPROVED", "DISMISSED")]
        accepted = [e["createdAt"] for e in pr["timelineItems"]["nodes"] if e and e["label"]["name"] == accept_label]
        # Work after an earlier approval is the coder's time, not the person's, so the wait starts at the last one.
        before = [at for at in approved if accepted and at < max(accepted)]
        if before:
            waits["last_approval_to_person"].append(hours(before[-1], max(accepted)))
    ranked = lambda groups: {k: len(v) for k, v in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))}
    return {
        "merged": len(prs),
        "sent_back": {"once_or_more": sum(n for k, n in back.items() if k), "twice_or_more": sum(
            n for k, n in back.items() if k > 1)},
        "waits": {k: spread(v) for k, v in waits.items()},
        "slowest": sorted(slowest, reverse=True)[:10],
        "findings_without_class": len(unread),
        "pull_requests_per_class": ranked(classes),
        "pull_requests_per_class_important": ranked(important),
        "causes_on_two_or_more": {k: n for k, n in ranked(causes).items() if n > 1},
        "cause_tickets_new": sorted(new),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--since", required=True, help="first day, YYYY-MM-DD, UTC")
    p.add_argument("repos", nargs="+")
    a = p.parse_args()
    print(json.dumps(figures([pr for repo in a.repos for pr in fetch(repo, a.since)]), indent=1))


if __name__ == "__main__":
    main()
