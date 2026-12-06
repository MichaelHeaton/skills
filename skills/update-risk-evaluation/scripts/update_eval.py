#!/usr/bin/env python3
"""Exact parts of an update risk evaluation: the cook time and the comment check.

  update_eval.py cook-time --current 1.4.2 --target 1.5.0 --risk medium [--bump minor] [--config PATH]
      Prints the bump class, the recommended cook time and the mitigations the config requires, by the rule in
      SKILL.md step 5, so a person or a test can check an evaluation. All numbers come from the config (default:
      ../config.json).

  update_eval.py check-comment FILE
      Exits 0 when FILE holds every field of the comment format in SKILL.md, 1 and names each missing field
      otherwise.

Standard library only. Exit 2 on bad input, with the reason on stderr.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.json"
BUMPS = ("patch", "minor", "major")
RISKS = ("low", "medium", "high")
FIELDS = (
    "update evaluation:",
    "**Versions:**",
    "**What changes:**",
    "**Breaking changes and migrations:**",
    "**Mitigations before updating:**",
    "**Risk:**",
    "**Recommended cook time:**",
    "**Sources:**",
    "**Unknown:**",
)


class InputError(Exception):
    pass


def load_config(path):
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read config {path}: {exc}")
    for key, names in (("cook_time_days", BUMPS), ("risk_wait_multiplier", RISKS),
                       ("required_mitigations", BUMPS), ("risk_mitigations", RISKS)):
        missing = [n for n in names if n not in config.get(key, {})]
        if missing:
            raise InputError(f"config {path}: {key} lacks {', '.join(missing)}")
    return config


def version_parts(version):
    match = re.match(r"^v?(\d+(?:\.\d+)*)", version.strip())
    if not match:
        raise InputError(f"cannot read version '{version}'; pass --bump with the class from the release notes")
    return [int(p) for p in match.group(1).split(".")]


def infer_bump(current, target):
    """The first numeric component that differs decides: 1st major, 2nd minor, any later one patch."""
    old, new = version_parts(current), version_parts(target)
    width = max(len(old), len(new))
    old += [0] * (width - len(old))
    new += [0] * (width - len(new))
    for index, (a, b) in enumerate(zip(old, new)):
        if a != b:
            if b < a:
                raise InputError(f"target {target} is older than current {current}")
            return ("major", "minor", "patch")[min(index, 2)]
    raise InputError(f"target {target} is the same version as current {current}")


def cook_time(config, bump, risk):
    days = math.ceil(config["cook_time_days"][bump] * config["risk_wait_multiplier"][risk])
    mitigations = []
    for item in config["required_mitigations"][bump] + config["risk_mitigations"][risk]:
        if item not in mitigations:
            mitigations.append(item)
    return days, mitigations


def cmd_cook_time(args):
    config = load_config(args.config)
    if args.bump:
        bump, how = args.bump, "given"
    else:
        bump, how = infer_bump(args.current, args.target), "inferred from the version numbers"
    days, mitigations = cook_time(config, bump, args.risk)
    multiplier = config["risk_wait_multiplier"][args.risk]
    print(f"bump: {bump} ({how}, {args.current} -> {args.target})")
    print(f"cook time: {days} days ({bump} base {config['cook_time_days'][bump]} days, "
          f"risk {args.risk} x{multiplier:g}, rounded up)")
    print("required mitigations: " + ("; ".join(mitigations) if mitigations else "none"))
    return 0


def missing_fields(text):
    return [f for f in FIELDS if f not in text]


def cmd_check_comment(args):
    try:
        text = Path(args.file).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {args.file}: {exc}")
    missing = missing_fields(text)
    if missing:
        print("missing fields: " + ", ".join(missing))
        return 1
    print("all fields present")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    ct = sub.add_parser("cook-time")
    ct.add_argument("--current", required=True)
    ct.add_argument("--target", required=True)
    ct.add_argument("--risk", required=True, choices=RISKS)
    ct.add_argument("--bump", choices=BUMPS)
    ct.add_argument("--config", default=str(DEFAULT_CONFIG))
    ct.set_defaults(run=cmd_cook_time)
    cc = sub.add_parser("check-comment")
    cc.add_argument("file")
    cc.set_defaults(run=cmd_check_comment)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
