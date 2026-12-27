"""Pre-commit hook that fails a docstring or doc comment a change adds to code nothing outside the repository reads.

`no-internal-doc-comments` looks only at lines the change adds or edits, so an old one in a touched file passes. It
reads Python docstrings on functions and classes, and the comment block right above a Go, TypeScript, JavaScript or Vue
function or type. File headers and comments inside a body are left to the reviewer.
"""
import ast
import os
import re
import subprocess
import sys

GO_CODE = re.compile(r"^(?:func|type)\b")
JS_CODE = re.compile(
    r"^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?"
    r"(?:(?:async\s+)?function\b|class\b|interface\b|type\s+\w|enum\b|const\s+\w+\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)"
    r"\s*(?::[^=]+)?=>)")
CODE = {".go": GO_CODE, **dict.fromkeys((".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue"), JS_CODE)}
COMMENT_LINE = re.compile(r"^(?://|/\*|\*)")
DIRECTIVE = re.compile(r"^(?://(?:go:|export |lint:)|//\s*\+[a-z][\w-]*(?:[:=]|$)|"
                       r"//\s*nolint|//\s*(?:eslint|prettier|ts-|@ts-|biome-|istanbul)|//\s*Deprecated:|/\*\s*eslint)")
GENERATED = re.compile(r"(?m)^(?://|#)\s*(?:Code generated .* DO NOT EDIT|@generated)")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")
MESSAGE = ("this code is internal, so a comment that describes {name} goes; keep only a non-obvious why, on the line in "
           "the body that needs it (skills/comment-check/policy.md)")


def python_docs(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if ast.get_docstring(node, clean=False) is None or node.decorator_list or f"{node.name}.__doc__" in text:
            continue
        if isinstance(node, ast.ClassDef) and node.bases and not is_test_case(node):
            continue
        found.append((node.body[0].lineno, node.body[0].end_lineno, node.name))
    return found


def is_test_case(node):
    return any(ast.unparse(base).endswith("TestCase") for base in node.bases)


def block_docs(lines, code):
    found = []
    for i, line in enumerate(lines):
        if not code.match(line):
            continue
        top = i
        while top > 0 and COMMENT_LINE.match(lines[top - 1].strip()):
            top -= 1
        if top == 0 or (top == 1 and lines[0].startswith("#!")):
            continue
        text = [c for c in range(top, i) if not DIRECTIVE.match(lines[c].strip())]
        if text:
            found.append((text[0] + 1, text[-1] + 1, line.strip().rstrip("{( ")[:60]))
    return found


def internal_docs(text, path, added):
    if GENERATED.search(text[:2000]):
        return []
    ext = os.path.splitext(path)[1]
    docs = python_docs(text) if ext == ".py" else block_docs(text.splitlines(), CODE[ext]) if ext in CODE else []
    return sorted((first, name) for first, last, name in docs if any(n in added for n in range(first, last + 1)))


def git_output(*args):
    command = ["git", "-c", "core.quotePath=false", *args]
    return subprocess.run(command, capture_output=True, check=True).stdout.decode("utf-8", "replace")


def added_lines(paths):
    base, head = os.environ.get("PRE_COMMIT_FROM_REF"), os.environ.get("PRE_COMMIT_TO_REF")
    span, untracked = [f"{base}...{head}"], ""
    if not (base and head):
        born = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], capture_output=True).returncode == 0
        span = ["HEAD" if born else "--cached"]
        untracked = git_output("ls-files", "-z", "--others", "--exclude-standard", "--", *paths)
    diff = git_output("diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", *span, "--",
                      *paths)
    added, path = {}, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:].rstrip("\t")
        elif (hunk := HUNK.match(line)) and path:
            start, count = int(hunk[1]), int(hunk[2] or 1)
            added.setdefault(path, set()).update(range(start, start + count))
    added.update({new: range(1, sys.maxsize) for new in untracked.split("\0") if new})
    return added


def main(argv=None):
    paths = sys.argv[1:] if argv is None else argv
    if not paths:
        return 0
    added, failed = added_lines(paths), 0
    for path in paths:
        if path not in added:
            continue
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        for line, name in internal_docs(text, path, added[path]):
            print(f"{path}:{line}: {MESSAGE.format(name=name)}")
            failed = 1
    return failed
