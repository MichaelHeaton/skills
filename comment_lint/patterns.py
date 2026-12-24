"""Pre-commit hooks for the comment-policy findings a pattern can decide but a per-line pygrep regex cannot read safely:
section banners, punctuation left broken by an edit, doubled full stops, "until" workaround notes and bug-history notes
in code comments, and a literal backslash-n in Markdown prose.

Comments are found with the file type's own markers (the table in echo.py), so `#` is a comment in Python but not in
Go or JavaScript. Each file is read as bytes and split on newline bytes, as pygrep does, so a line number and a
non-ASCII character match what pre-commit reports.
"""
import re
import sys

from comment_lint.echo import SLASH, markers_for

ASCII_RULE = "-=*#~_/\\\\"
# Tofu test files use `# ── run 7: topic ──` banners: two box-drawing characters already make a rule.
BOX_RULE = "─━═"
RULE = rf"(?:[{ASCII_RULE}]{{3,}}|[{BOX_RULE}]{{2,}})"
BANNER = re.compile(
    rf"^(?P<left>{RULE})?\s*(?P<words>[^{ASCII_RULE}{BOX_RULE}|+│]*?)\s*(?P<right>{RULE})?$")
BANNER_MAX_WORDS = 8
EMACS_MODELINE = "-*-"

# A bracket left open at the end needs a space before it and a comma before a close bracket needs one after it, so
# emoticons, calls and one-element tuples pass.
BROKEN_PUNCTUATION = re.compile(r"\s\($|\(\s+\)|\(\s*[,;/]+\s*\)|\(\s*,|,\s+\)")
# Only after a letter or a closing bracket: an ellipsis, `../`, `'..'`, a `1..5` range and an RST `.. _x:` pass.
DOUBLED_FULL_STOP = re.compile(r"(?<=[A-Za-z)\]])\.\.(?![.\w/\\])")

# A note waits on work when "until" names the work: `it`/`this`/`that` moving or landing, or a PR, ticket, change or
# migration finishing, or when a remove verb waits for such work to be "in" ("once the patch is in", not "once the PR
# merges"). A job, pod, lock or pipeline finishing is what the code waits for, so those pass.
STATUS_VERBS = (r"lands?|landed|ships|shipped|moves|is\s+moved|is\s+retired|retires|is\s+migrated|migrates|"
                r"goes\s+away")
DONE_VERBS = rf"{STATUS_VERBS}|merges|is\s+merged|is\s+fixed|gets\s+fixed|is\s+deployed|is\s+done"
WORK = r"pr|pull\s+request|ticket|change|migration|fix|patch|upgrade|cutover|refactor|rewrite"
REMOVE = r"remove|drop|delete|revert"
# Only a bracket naming the copy tells a leftover from a copy the code makes and removes at run time.
LEFTOVER = r"copy\s+\([^)]*\)|(?:shim|workaround)(?:\s+\([^)]*\))?"
WORKAROUND = re.compile(
    rf"\buntil\s+(?:it|this|that)\s+(?:{STATUS_VERBS})\b"
    rf"|\buntil\s+(?:the|a|this|that|our)\s+(?:[\w-]+\s+){{0,2}}?(?:{WORK})\b[^.;,:]*?\s(?:{DONE_VERBS})\b"
    r"|\buntil\s+(?:a|the|this|that|someone|we)\s+(?:change|pr|fix|patch|migration|upgrade|release|rollout|cutover"
    r"|ticket)\b"
    r"|\b(?:only|temporar(?:y|ily))\s+until\b|\buntil\s+then\b|\bfor\s+now\b"
    rf"|\b(?:{REMOVE})\s+(?:this|these|me)\b[^.;]*\bonce\b"
    rf"|\b(?:{REMOVE})\s+it\s+once\s+settled\b"
    rf"|\b(?:{REMOVE})\b[^.;]*\bonce\s+(?:the|a|this|that)\s+(?:[\w-]+\s+){{0,2}}?(?:{WORK})"
    r"\s+is\s+in(?=\s*(?:$|[.,;:)]))"
    rf"|\b(?:{REMOVE})\s+after\s+(?:one|a|the\s+first)\s+clean\s+(?:[\w-]+\s+){{0,2}}?(?:apply|run|deploy)\b"
    r"|\buntil\s+(?:it|this|that)\s+is\s+(?:applied|built)\b"
    rf"|\buntil\s+the\s+(?:[\w-]+\s+){{0,3}}?(?:{LEFTOVER})\s+is\s+(?:removed|retired)\b"
    r"|\bstays?\s+until\s+(?:a|the)\s+(?:[\w-]+\s+){0,3}?has\s+opened\s+a\s+(?:pr|pull\s+request)\b",
    re.I)

HISTORY = re.compile(
    r"\b(?:was|were)\s+(?:refused|rejected|dropped|lost|broken|ignored|skipped)\b[^.;]*,\s*so\b"
    r"|\bso\b(?:(?!\b(?:is|are|be|been|gets?)\b)[^.;])*\bnever\s+[a-z]+ed\b"
    r"|\b(?:was|were)\s+once\b|\b(?:it|this|that|we|they|which)\s+used\s+to\b"
    r"|\b(?:before|until)\s+(?:this|the|that)\s+(?:fix|change|commit|patch|pr)\b"
    r"|\b(?:fixe[sd]|fixing)\s+(?:a|an|the|this)\s+(?:bug|regression|race|crash|leak)\b"
    r"|(?:^|[.;:]\s+)formerly\b"
    r"|\b(?:moved|ported)\s+here\s+from\b|\b(?:was|were)\s+(?:moved|ported)\s+from\b",
    re.I)

LITERAL_NEWLINE = re.compile(r"\\n")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+).+?\1")
MARKDOWN = re.compile(r"\.(?:md|markdown)$", re.I)


def read_lines(path):
    """The file's lines as pre-commit's pygrep sees them, or None for a file that is not UTF-8 text."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def comments(lines, path):
    """(line number, comment text, whether the comment is the whole line), with `/* */` blocks in `//` languages."""
    markers = markers_for(path)
    if not markers:
        return []
    alternation = "|".join(markers)
    whole = re.compile(rf"^\s*(?:{alternation})(?P<text>.*)$")
    inline = re.compile(rf"\s(?:{alternation})(?P<text>.*)$")
    block_open = re.compile(r"(?:^|\s)/\*+(?P<text>.*)$") if SLASH in markers else None
    out, in_block = [], False
    for n, line in enumerate(lines, 1):
        if in_block:
            end = line.find("*/")
            body = line if end < 0 else line[:end]
            out.append((n, re.sub(r"^\s*\*+", "", body).strip(), True))
            in_block = end < 0
            continue
        m = whole.match(line)
        if m:
            out.append((n, m["text"].strip(), True))
            continue
        m = block_open.search(line) if block_open else None
        if m:
            text, end = m["text"], m["text"].find("*/")
            in_block = end < 0
            out.append((n, (text if end < 0 else text[:end]).strip(), not line[:m.start()].strip()))
            continue
        m = inline.search(line)
        if m:
            out.append((n, m["text"].strip(), False))
    return out


def markdown_prose(lines):
    out, fence = [], None
    for n, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        out.append((n, CODE_SPAN.sub("", line)))
    return out


def is_banner(text):
    if EMACS_MODELINE in text:
        return False
    m = BANNER.match(text)
    return bool(m and (m["left"] or m["right"]) and len(m["words"].split()) <= BANNER_MAX_WORDS)


def banners(lines, path):
    return [(n, text) for n, text, whole in comments(lines, path) if whole and is_banner(text)]


def broken_punctuation(lines, path):
    return [(n, text) for n, text, _ in comments(lines, path) if BROKEN_PUNCTUATION.search(text)]


def doubled_full_stops(lines, path):
    found = markdown_prose(lines) if MARKDOWN.search(path) else [(n, t) for n, t, _ in comments(lines, path)]
    return [(n, text.strip()) for n, text in found if DOUBLED_FULL_STOP.search(text)]


def workarounds(lines, path):
    return [(n, text) for n, text, _ in comments(lines, path) if WORKAROUND.search(text)]


def histories(lines, path):
    return [(n, text) for n, text, _ in comments(lines, path) if HISTORY.search(text)]


def literal_newlines(lines, _path):
    return [(n, text.strip()) for n, text in markdown_prose(lines) if LITERAL_NEWLINE.search(text)]


CHECKS = {
    "no-section-banner-comments": (banners, "section banner comment; the code below names itself, delete it"),
    "no-broken-punctuation-in-comments": (
        broken_punctuation, "broken punctuation, such as an empty or unclosed bracket, left by an edit"),
    "no-doubled-full-stops": (doubled_full_stops, "doubled full stop"),
    "no-until-workaround-comments": (
        workarounds, "workaround note that waits for other work; the ticket holds the plan, delete it"),
    "no-history-comments": (histories, "history note; git and the tracker hold what the code used to do"),
    "no-literal-newline-in-markdown": (literal_newlines, "literal \\n in Markdown text; use a real line break"),
}


def run(hook_id, paths):
    check, what = CHECKS[hook_id]
    failed = 0
    for path in paths:
        lines = read_lines(path)
        if lines is None:
            continue
        for n, found in check(lines, path):
            print(f"{path}:{n}: {what}: {found}")
            failed = 1
    return failed


def _main(hook_id):
    return lambda argv=None: run(hook_id, sys.argv[1:] if argv is None else argv)


main_banners = _main("no-section-banner-comments")
main_broken_punctuation = _main("no-broken-punctuation-in-comments")
main_doubled_full_stops = _main("no-doubled-full-stops")
main_workarounds = _main("no-until-workaround-comments")
main_histories = _main("no-history-comments")
main_literal_newlines = _main("no-literal-newline-in-markdown")
