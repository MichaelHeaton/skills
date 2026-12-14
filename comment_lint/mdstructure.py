"""Pre-commit hooks for Markdown structure slips: a change-log bullet out of date order, a blank line splitting a tight
list, a numbered list that starts past 1 or skips a number, and a runbook missing its folder's template headings.

Run from the repository root, as pre-commit does. Files are read as bytes and decoded as UTF-8; a file that is not
UTF-8 is skipped. Put `md-structure: ignore` in an HTML comment on a line, or the line above, to silence it there.
"""
import os
import re
import sys
from datetime import date

IGNORE = re.compile(r"md-structure:\s*ignore")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
ITEM = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])(?:[ \t]+(.*))?$")
RULE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
CHANGELOG_TITLE = re.compile(r"^change[ -]?log$", re.I)
PLACEHOLDER = re.compile(r"[<{][^>}]*[>}]")
MONTHS = {m: i for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
LEAD = r"^[\s*_`\[(]*"
ISO_DATE = re.compile(LEAD + r"(\d{4})-(\d{2})-(\d{2})\b")
DAY_FIRST = re.compile(LEAD + r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?,?\s+(\d{4})\b")
MONTH_FIRST = re.compile(LEAD + r"([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b")
TEMPLATE = "TEMPLATE.md"


def read_lines(path):
    try:
        with open(path, "rb") as f:
            text = f.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def prose(lines):
    """(line number, text, ignored) for every line outside fenced code."""
    fence, out = None, []
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if m and (fence is None or m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence)):
            fence = None if fence else m.group(1)
            continue
        if fence is None:
            skip = bool(IGNORE.search(line) or (i and IGNORE.search(lines[i - 1])))
            out.append((i + 1, line, skip))
    return out


def parse_date(text):
    try:
        if m := ISO_DATE.match(text):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := DAY_FIRST.match(text):
            return date(int(m[3]), MONTHS[m[2].lower()], int(m[1]))
        if m := MONTH_FIRST.match(text):
            return date(int(m[3]), MONTHS[m[1].lower()], int(m[2]))
    except (KeyError, ValueError):
        return None
    return None


def heading_text(text):
    return re.sub(r"[*_`]", "", text).strip().lower()


def changelog_order(lines):
    """Dated top-level bullets under a Change log heading that break the order most of that section's entries follow."""
    found, entries, in_log = [], [], False

    def close():
        rising = sum(b[1] > a[1] for a, b in zip(entries, entries[1:]))
        falling = sum(b[1] < a[1] for a, b in zip(entries, entries[1:]))
        for (_, before, _), (n, when, skip) in zip(entries, entries[1:]):
            if not skip and ((rising > falling and when < before) or (rising <= falling and when > before)):
                found.append((n, when.isoformat()))
        entries.clear()

    for n, line, skip in prose(lines):
        if m := HEADING.match(line):
            close()
            in_log = bool(CHANGELOG_TITLE.match(heading_text(m[2])))
        elif in_log and (m := ITEM.match(line)) and not m[1] and m[2] in "-*+" and m[3]:
            when = parse_date(m[3])
            if when:
                entries.append((n, when, skip))
    close()
    return found


class Run:
    def __init__(self, key, indent, number, n, skip):
        self.key, self.indent, self.loose = key, indent, False
        self.numbers, self.lines, self.skips, self.gaps = [number], [n], [skip], []


def indent_of(spaces):
    return len(spaces.expandtabs(4))


def finish(run, found):
    """Report one finished list: a blank line only some gaps have, then the numbering of an ordered list."""
    if not run.loose and any(run.gaps) and not all(run.gaps):
        for n, gap, skip in zip(run.lines[1:], run.gaps, run.skips[1:]):
            if gap and not skip:
                found.append((n, "blank line inside a tight list"))
    if not run.key.startswith("ol"):
        return
    nums = run.numbers
    if nums[0] not in (0, 1) and not run.skips[0]:
        found.append((run.lines[0], f"numbered list starts at {nums[0]}, not 1"))
    repeated = len(nums) > 1 and nums[0] == nums[1]
    for k in range(1, len(nums)):
        want = nums[0] if repeated else nums[0] + k
        if nums[k] != want and not run.skips[k]:
            found.append((run.lines[k], f"numbered item is {nums[k]}, expected {want}"))


def list_problems(lines):
    """Blank lines inside a list that is otherwise tight, and ordered lists that start past 1, skip or repeat a number.

    A list whose items hold several blocks, or whose every gap is blank, is a loose list and is left alone."""
    found, runs, blank = [], [], False

    def pop_while(test):
        while runs and test(runs[-1]):
            finish(runs.pop(), found)

    for n, line, skip in prose(lines):
        if not line.strip():
            blank = True
            continue
        item = ITEM.match(line)
        if item and RULE.match(line):
            item = None
        if item:
            indent = indent_of(item[1])
            pop_while(lambda r: r.indent > indent)
            ordered = item[2][0].isdigit()
            key = "ol" + item[2][-1] if ordered else "ul" + item[2]
            number = int(item[2][:-1]) if ordered else None
            if runs and runs[-1].indent == indent and runs[-1].key == key:
                run = runs[-1]
                run.numbers.append(number)
                run.lines.append(n)
                run.skips.append(skip)
                run.gaps.append(blank)
            else:
                pop_while(lambda r: r.indent == indent)
                runs.append(Run(key, indent, number, n, skip))
        else:
            indent = indent_of(line[:len(line) - len(line.lstrip())])
            if HEADING.match(line) or RULE.match(line):
                pop_while(lambda r: r.indent >= indent)
            elif blank:
                pop_while(lambda r: r.indent >= indent)
                if runs:
                    runs[-1].loose = True
        blank = False
    pop_while(lambda r: True)
    return sorted(found)


def template_headings(path):
    lines = read_lines(path)
    out = []
    for _, line, _ in prose(lines or []):
        if (m := HEADING.match(line)) and not PLACEHOLDER.search(m[2]):
            out.append((len(m[1]), heading_text(m[2])))
    return out


def find_template(path, root="."):
    here = os.path.dirname(path)
    while True:
        candidate = os.path.join(root, here, TEMPLATE)
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(here)
        if not here or parent == here:
            return None
        here = parent


def missing_headings(lines, path, root="."):
    if os.path.basename(path) == TEMPLATE:
        return []
    template = find_template(path, root)
    if template is None:
        return []
    have = {(len(m[1]), heading_text(m[2])) for _, line, _ in prose(lines) if (m := HEADING.match(line))}
    return [(1, f"{'#' * level} {text}") for level, text in template_headings(template) if (level, text) not in have]


def report(rows, what):
    for path, n, found in rows:
        print(f"{path}:{n}: {what}: {found}")
    return 1 if rows else 0


def collect(paths, check):
    rows = []
    for path in paths:
        lines = read_lines(path)
        rows += [(path, n, found) for n, found in check(lines, path)] if lines is not None else []
    return rows


def run_changelog(paths):
    rows = collect(paths, lambda lines, _: changelog_order(lines))
    return report(rows, "change-log bullet out of date order (the section's other entries set the order)")


def run_lists(paths):
    return report(collect(paths, lambda lines, _: list_problems(lines)), "list structure")


def run_runbook(paths):
    rows = collect(paths, missing_headings)
    return report(rows, f"runbook lacks a heading its folder's {TEMPLATE} has")


def main_changelog(argv=None):
    return run_changelog(sys.argv[1:] if argv is None else argv)


def main_lists(argv=None):
    return run_lists(sys.argv[1:] if argv is None else argv)


def main_runbook(argv=None):
    return run_runbook(sys.argv[1:] if argv is None else argv)
