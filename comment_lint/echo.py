"""Pre-commit hooks that fail a comment or docstring which only says the name of the code it documents.

`no-name-echo-comments` reads lines, so it works for any language with `#` or `//` comments. `no-name-echo-docstrings`
parses Python, so it reads only `.py` files. Both compare words, not text: identifiers split on case, digits and
underscores, articles dropped, and a trailing "s" stripped so "Gets user" and "get_user" match.
"""
import ast
import re
import sys

ARTICLES = {"a", "an", "the"}
COMMENT = re.compile(r"^\s*(?:#(?!!)|//(?![/!]))\s?(?P<text>.*)$")
DIRECTIVE = re.compile(r"^(?:\w[\w-]*:|-\*-|noqa\b|type:|nolint\b|eslint|prettier|ts-|istanbul|shellcheck)", re.I)
# A Go method receiver, `(r *Reader)`, sits between `func` and the method name.
DEF_PREFIX = re.compile(
    r"^\s*(?:(?:export|default|async|pub|public|private|protected|static|final|readonly|const|let|var|local|"
    r"def|func|function|fn|class|struct|interface|enum|type)\s+|\([^)]*\)\s*)*")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[0-9]|\b|_)|[A-Z]?[a-z]+|[0-9]+")


def words(text):
    out = []
    for part in re.findall(r"[A-Za-z0-9]+", text):
        for w in WORD.findall(part):
            w = w.lower()
            if w in ARTICLES:
                continue
            out.append(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out


def first_identifier(code_line):
    m = IDENT.match(DEF_PREFIX.sub("", code_line, count=1))
    return m.group(0) if m else None


def echo_comments(lines):
    hits = []
    for i, line in enumerate(lines):
        m = COMMENT.match(line)
        if not m:
            continue
        text = m.group("text").strip()
        if not re.search(r"[A-Za-z]", text) or DIRECTIVE.match(text):
            continue
        nxt = next((l for l in lines[i + 1:] if l.strip()), None)
        if nxt is None or COMMENT.match(nxt):
            continue
        name = first_identifier(nxt)
        if name and words(text) and words(text) == words(name):
            hits.append((i + 1, text))
    return hits


def echo_docstrings(source):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        doc = ast.get_docstring(node, clean=True)
        if doc is None or "\n" in doc.strip():
            continue
        if words(doc) and words(doc) == words(node.name):
            hits.append((node.body[0].lineno, node.name))
    return hits


def _run(argv, check, what):
    failed = 0
    for path in argv:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, found in check(text):
            print(f"{path}:{lineno}: {what}: {found}")
            failed = 1
    return failed


def main_comments(argv=None):
    return _run(sys.argv[1:] if argv is None else argv, lambda t: echo_comments(t.splitlines()),
                "comment only repeats the next line's name; delete it or say why")


def main_docstrings(argv=None):
    return _run(sys.argv[1:] if argv is None else argv, echo_docstrings,
                "docstring only repeats the name; delete it or say what the name cannot")
