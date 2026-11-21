#!/usr/bin/env python3
"""Lint provenance records for skills adapted from an external source.

A skill adapted from elsewhere records where it came from AND which state was
reviewed, in skills/<name>/provenance.yaml, so a later review can diff against
exactly what was seen. A source URL alone is not enough: upstream moves on, and
"whatever upstream is now" is not what was reviewed (ai-skills PR 904).

Skills keep the Agent Skills frontmatter (name, description) only, so provenance
never goes in SKILL.md frontmatter.

Usage: lint_provenance.py [skills_dir]   (default: skills)
Exit 0 when clean, 1 when any problem is found.
"""
import datetime
import re
import sys
from pathlib import Path

REQUIRED = ("source", "ref", "date")
MOVING_REFS = {"main", "master", "head", "latest", "trunk", "develop", "default"}
FRONTMATTER_FORBIDDEN = ("adapted_from", "adapted_ref", "adapted_date", "metadata")


def parse_flat_yaml(text):
    """Parse `key: value` lines (a YAML subset, no dependency). Ignores blanks and # comments."""
    out = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        out[key.strip()] = value.strip().strip("\"'")
    return out


def frontmatter_keys(skill_md):
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return []
    block = text.split("---", 2)[1] if text.count("---") >= 2 else ""
    return [m.group(1) for m in re.finditer(r"^([A-Za-z_][\w-]*)\s*:", block, re.M)]


def check_record(path):
    problems = []
    rec = parse_flat_yaml(path.read_text(encoding="utf-8"))
    for key in REQUIRED:
        if not rec.get(key):
            problems.append(f"{path}: missing '{key}' (source, ref and date are all required)")
    src = rec.get("source", "")
    if src and not re.match(r"^https://\S+$", src):
        problems.append(f"{path}: 'source' must be an https URL, got '{src}'")
    ref = rec.get("ref", "")
    if ref and ref.lower() in MOVING_REFS:
        problems.append(
            f"{path}: 'ref' is a moving name ('{ref}'); record a tag, release or commit that does not move"
        )
    date = rec.get("date", "")
    if date:
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            problems.append(f"{path}: 'date' must be an ISO date YYYY-MM-DD, got '{date}'")
    return problems


def lint(skills_dir):
    problems = []
    root = Path(skills_dir)
    if not root.is_dir():
        return problems
    for skill in sorted(p for p in root.iterdir() if p.is_dir()):
        skill_md = skill / "SKILL.md"
        if skill_md.is_file():
            for key in frontmatter_keys(skill_md):
                if key in FRONTMATTER_FORBIDDEN:
                    problems.append(
                        f"{skill_md}: '{key}' in frontmatter; skills keep name and description only. "
                        f"Record provenance in {skill / 'provenance.yaml'}"
                    )
        record = skill / "provenance.yaml"
        if record.is_file():
            problems.extend(check_record(record))
    return problems


def main(argv):
    problems = lint(argv[1] if len(argv) > 1 else "skills")
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
