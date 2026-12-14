"""Pre-commit hooks that fail when a Markdown file or a pipeline names something the repository does not have: a
relative link or repo path that is missing, a `make` target the root Makefile lacks, and a check script no pipeline runs.

Run from the repository root, as pre-commit does. Files are read as bytes and decoded as UTF-8; a file that is not
UTF-8 is skipped. Mark an intentional example with `doc-refs: ignore` in an HTML comment on its line or the line
above, or name what it points at in `.doc-refs-allow` at the repository root: one path or fnmatch pattern per line,
or `make <target>`, with `#` comments.
"""
import fnmatch
import os
import re
import sys

IGNORE = re.compile(r"doc-refs:\s*ignore")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^)]*[\"'])?\s*\)")
IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^)]*[\"'])?\s*\)")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
PATH_EXTENSIONS = (
    "md", "py", "yaml", "yml", "json", "toml", "sh", "tf", "tfvars", "go", "js", "ts", "txt", "cfg", "ini", "hcl",
    "j2", "sql", "xml", "html", "css", "csv", "lock", "mk")
PATH_TOKEN = re.compile(r"^[\w.@+-][\w./@+-]*$")
LOCATION_SUFFIX = re.compile(r"(?::\d+(?::\d+)?|#L?\d+(?:-L?\d+)?)$")
MAKE_WORDS = re.compile(r"(?:^|&&|\|\|?|;|\$\()\s*(?:\$\s+)?make((?:\s+[^\s;&|)`]+)+)")
MAKE_TARGET = re.compile(r"^([A-Za-z0-9_.%/@-]+(?:[ \t]+[A-Za-z0-9_.%/@-]+)*)[ \t]*:(?![=:])", re.M)
MAKEFILES = ("GNUmakefile", "makefile", "Makefile")
PROSE_WORDS = {"a", "an", "it", "sense", "sure", "that", "the", "them", "this", "your"}
ALLOW_FILE = ".doc-refs-allow"
PIPELINE_DIRS = (".woodpecker", ".github/workflows")


def read_lines(path):
    try:
        with open(path, "rb") as f:
            text = f.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def allowed(root="."):
    lines = read_lines(os.path.join(root, ALLOW_FILE)) or []
    entries = [line.split("#", 1)[0].strip() for line in lines]
    targets = {e.split(None, 1)[1].strip() for e in entries if e.startswith("make ")}
    return [e for e in entries if e and not e.startswith("make ")], targets


def ignored(lines, index):
    return bool(IGNORE.search(lines[index]) or (index and IGNORE.search(lines[index - 1])))


def scan(lines):
    fence, out = None, []
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if m and (fence is None or m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence)):
            fence = None if fence else m.group(1)
            continue
        if not ignored(lines, i):
            out.append((i + 1, line, fence is not None))
    return out


NAME_BOUNDARY = r"(?<![A-Za-z0-9_.-])%s(?![A-Za-z0-9_-]|\.[A-Za-z0-9])"


def top_level(root="."):
    try:
        return {e for e in os.listdir(root) if not e.startswith(".")}
    except OSError:
        return set()


def looks_like_path(token, tops):
    if "/" not in token or not PATH_TOKEN.match(token) or "//" in token or ".." in token.split("/")[1:]:
        return False
    token = token.rstrip("/")
    ext = token.rsplit(".", 1)[-1].lower() if "." in token.rsplit("/", 1)[-1] else ""
    return ext in PATH_EXTENSIONS or token.split("/")[0] in tops


def exists(target, doc, root=".", link=False):
    if target.startswith("/"):
        candidates = [os.path.join(root, target.lstrip("/"))]
    elif link:
        candidates = [os.path.join(os.path.dirname(doc), target)]
    else:
        candidates, here = [], os.path.dirname(doc)
        while True:
            candidates.append(os.path.join(here, target))
            if not here or here == os.path.dirname(here):
                break
            here = os.path.dirname(here)
        candidates.append(os.path.join(root, target))
    return any(os.path.exists(c) for c in candidates)


def missing_paths(lines, doc, root="."):
    tops, found = top_level(root), []
    patterns, _ = allowed(root)
    for n, line, fenced in scan(lines):
        if fenced:
            continue
        spans = [m.group(2).strip() for m in CODE_SPAN.finditer(line)]
        plain = CODE_SPAN.sub("", line)
        for m in [*LINK.finditer(plain), *IMAGE.finditer(plain)]:
            target = m.group(1).split("#", 1)[0].split("?", 1)[0]
            if (target and not SCHEME.match(target) and not target.startswith("//")
                    and not exists(target, doc, root, link=True)
                    and not any(fnmatch.fnmatchcase(target, p) for p in patterns)):
                found.append((n, target))
        for span in spans:
            token = LOCATION_SUFFIX.sub("", span)
            if (looks_like_path(token, tops) and not exists(token, doc, root)
                    and not any(fnmatch.fnmatchcase(token, p) for p in patterns)):
                found.append((n, token))
    return found


def make_targets(root="."):
    for name in MAKEFILES:
        try:
            with open(os.path.join(root, name), "rb") as f:
                text = f.read().decode("utf-8", "replace")
        except OSError:
            continue
        targets = set()
        for m in MAKE_TARGET.finditer(text):
            targets.update(m.group(1).split())
        return targets
    return None


def missing_make_targets(lines, root="."):
    targets, found = make_targets(root), []
    _, extra = allowed(root)
    for n, line, fenced in scan(lines):
        texts = [line] if fenced else [m.group(2) for m in CODE_SPAN.finditer(line)]
        for text in texts:
            for m in MAKE_WORDS.finditer(text):
                words = [w for w in m.group(1).split() if not w.startswith("-") and "=" not in w]
                for word in words[:1]:
                    is_name = re.match(r"^[A-Za-z0-9_.-][A-Za-z0-9_./-]*$", word)
                    if (is_name and (targets is None or word not in targets)
                            and word not in extra and word not in PROSE_WORDS):
                        found.append((n, word))
    return found


def pipeline_text(root="."):
    parts = []
    for folder in PIPELINE_DIRS:
        for base, _, names in os.walk(os.path.join(root, folder)):
            for name in sorted(names):
                try:
                    with open(os.path.join(base, name), "rb") as f:
                        parts.append(f.read().decode("utf-8", "replace"))
                except OSError:
                    continue
    return "\n".join(parts)


def unwired(paths, root="."):
    text = pipeline_text(root)
    return [p for p in paths if not re.search(NAME_BOUNDARY % re.escape(os.path.basename(p)), text)]


def report(rows, what):
    for path, n, target in rows:
        print(f"{path}:{n}: {what}: {target}")
    return 1 if rows else 0


def run_paths(paths):
    rows = []
    for path in paths:
        lines = read_lines(path)
        rows += [(path, n, t) for n, t in missing_paths(lines, path)] if lines is not None else []
    return report(rows, "no such path (mark an example with <!-- doc-refs: ignore -->)")


def run_make_targets(paths):
    rows = []
    for path in paths:
        lines = read_lines(path)
        rows += [(path, n, t) for n, t in missing_make_targets(lines)] if lines is not None else []
    return report(rows, "no such target in the root Makefile")


def run_wired_in(paths):
    rows = [(p, 1, os.path.basename(p)) for p in unwired(paths)]
    return report(rows, "named by no file in .woodpecker/ or .github/workflows/")


def main_paths(argv=None):
    return run_paths(sys.argv[1:] if argv is None else argv)


def main_make_targets(argv=None):
    return run_make_targets(sys.argv[1:] if argv is None else argv)


def main_wired_in(argv=None):
    return run_wired_in(sys.argv[1:] if argv is None else argv)
