#!/usr/bin/env python3
"""Lint and render Claude project profiles. Standard library only.

  claude_projects.py lint   [--dir profiles/claude-projects]
  claude_projects.py render <slug> --ticket-url URL_BASE [--dir ...]

lint exits 1 and prints one line per problem. render prints the instruction text to paste into the project.
"""
import argparse
import re
import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "profiles" / "claude-projects"
SCALARS = ["slug", "display_name", "emoji", "colour", "icon_status", "status", "template",
           "example_ticket", "models_coordinator", "models_threads", "continue_on_reset", "environment"]
LISTS = ["iris_projects", "iris_spaces", "repos", "connectors"]
COLOURS = {"red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "grey"}
ICON_STATUS = {"proposed", "approved"}
STATUS = {"draft", "approved"}
ENV_KEYS = {"tracker.ticket_url"}          # filled from the environment's answer file
PROJECT_KEYS = {"project.example_ticket", "project.standing_rules", "workspace.suite"}
WORKSPACE_SUITES = {"google", "m365"}
OPEN_VALUES = {"to-confirm", "none-yet"}   # allowed only while a project is a draft
# Rules every instruction text must carry: (name, regex on the rendered text), per template.
COMMON_RULES = [
    ("test-per-finding rule", r"fails on the old code, or a stated reason why none is possible"),
    ("ticket is the one source of truth", r"The ticket is the one source of truth"),
    ("ticket references are links", r"hand step is a link: .+/<REF>"),
    ("no ! in double quotes (zsh)", r"containing ! inside double quotes"),
    ("dates and times in Mountain", r"Mountain"),
    ("tickets go to the coder by ref, not a sub-agent or pasted handoff", r"Tickets go to the coder by ref"),
    ("session does not claim or lease the ticket", r"Don't claim the ticket or take a lease in this session"),
]
HOMELAB_RULES = COMMON_RULES + [
    ("App PR rule (Agent Author PR, patch mode)", r"Agent Author PR workflow in [^\n]*? in patch mode"),
    ("never push a branch", r"Never push a branch"),
    ("PR Review Post reviewer rule", r"PR Review Post"),
    ("workflow file changes go through Agent Author PR", r"workflow file \(under \.github/workflows/\) goes through Agent Author PR"),
    ("only executable changes go on the ticket as a patch", r"new executable file, a mode change or deleting an executable file goes on the ticket as a tested, gzip-attached patch"),
    ("someone else's PR is brought up to date by the merge train, update-branch or the coder, never a pushed merge",
     r"never merge main into its branch here and never push to it\. `mergeable_state` `behind`: leave it, the merge train updates[^\n]*auto-merge off[^\n]*approved and next to merge, call GitHub's update-branch[^\n]*with no conflicts: call GitHub's update-branch[^\n]*start the coder on the PR"),
]
# Wording that must not come back: (name, regex on the template text), per template.
OLD_WORDING = {
    "_template.md": [("workflow changes sent as a patch for the owner", r"workflow or other executable file goes on the ticket")],
}
CLUB_RULES = COMMON_RULES + [
    ("never push a branch", r"Never push a branch"),
    ("no PRs until the App is installed", r"No pull requests yet"),
    ("workspace suite", r"office tools are (?:\[\[ workspace\.suite \]\]|google|m365) \("),
]
TEMPLATES = {"_template.md": HOMELAB_RULES, "_template-club.md": CLUB_RULES}
# Own-setup projects (template: own) must carry none of these.
HOMELAB_TERMS = ["homelab-infra", "Agent Author PR", "Terrarium-Agent", "platform-bootstrap", "Vault", "PR Review Post"]
# Environment-specific or stale terms blocked from the repo. Any standalone 12-digit
# number is blocked as a possible AWS account ID, so no real one is written here.
BANNED = [r"specterrealm", r"\bKong\b", r"\b\d{12}\b", r"\bPlane\b", r"\bAdobe\b", r"\bUV Cyber\b", r"\bUVCYBER\b",
          r"https?://\S*\.(?:specterrealm|mccleaton)\.", r"\brealm\b"]
BANNED_EXEMPT = ("Kong (being replaced by agentgateway)",)  # naming a stale fact to flag is allowed


def parse(text):
    """Tiny front matter parser: `key: value` and `key:` followed by `  - item` lines. Returns (meta, body)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("no front matter")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("front matter not closed")
    meta, key = {}, None
    for raw in lines[1:end]:
        if not raw.strip():
            continue
        m = re.match(r"^(\w+):\s*(.*)$", raw)
        if m:
            key = m.group(1)
            val = m.group(2).strip()
            meta[key] = [] if val == "" else val.strip("\"'")
        elif re.match(r"^\s+-\s+", raw) and isinstance(meta.get(key), list):
            meta[key].append(re.sub(r"^\s+-\s+", "", raw).strip())
        else:
            raise ValueError("cannot parse line: " + raw)
    return meta, "\n".join(lines[end + 1:])


def sections(body):
    out, cur = {}, None
    for line in body.split("\n"):
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            cur = m.group(1).strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def template_text(directory, name="_template.md"):
    lines = (Path(directory) / name).read_text(encoding="utf-8").split("\n")
    idx = [i for i, l in enumerate(lines) if l.strip() == "---"]
    if len(idx) < 2:
        raise ValueError("_template.md needs the instruction text between two --- lines")
    return "\n".join(lines[idx[0] + 1:idx[-1]]).strip("\n")


def render_text(tmpl, meta, secs, ticket_url=None):
    subs = {"project.example_ticket": meta.get("example_ticket", ""),
            "project.standing_rules": secs.get("Standing rules", ""),
            "workspace.suite": meta.get("workspace_suite", "")}
    if ticket_url is not None:
        subs["tracker.ticket_url"] = ticket_url.rstrip("/")
    return re.sub(r"\[\[\s*([\w.]+)\s*\]\]", lambda m: subs.get(m.group(1), m.group(0)), tmpl)


# Cloud environments drop OTEL_* variables before a session starts (agent-terrarium runbook 5): the metrics settings ride
# in the setup script, and the Loki settings are two plain variables. Telemetry is labelled per environment by LOKI_HOST.
ENV_REQUIRED_VARS = {"LOKI_URL=[[ grafana.loki_url ]]"}
ENV_LABEL_VAR = "LOKI_HOST"
SETUP_SCRIPT_PREFIX = "generated by make -s cloud-setup"
NO_EXTRA_DOMAINS = "none (package managers on)"
ENV_REQUIRED_SECRETS = {"loki_write", "otlp_write"}
ENV_HOSTS = {"[[ grafana.loki_host ]]", "[[ grafana.otlp_host ]]"}   # allowed through their network secrets, never the allowlist
ENV_SCALARS = ["slug", "name", "status", "purpose", "setup_script"]
ENV_LISTS = ["projects", "network_allowlist", "env_vars", "secrets"]
# A value, not a reference: well-known token prefixes, or a long unbroken token-like run.
SECRET_VALUE = re.compile(r"(glc_|glsa_|ghp_|gho_|github_pat_|sk-ant|xox[bp]-|AKIA[0-9A-Z]{12}|eyJ[\w-]{8,}|\b[A-Za-z0-9+/=_-]{32,}\b)")


def lint_environments(envdir, project_meta, problems):
    """project_meta: {slug: meta}. Every project's environment must exist, list it back and carry the telemetry settings."""
    d = Path(envdir)
    if not d.is_dir():
        problems.append("cloud-environments: folder missing")
        return
    envs, seen_sources, seen_hosts = {}, {}, {}
    for f in sorted(p for p in d.glob("*.md") if not p.name.startswith("_")):
        label = f"cloud-environments/{f.name}"
        text = f.read_text(encoding="utf-8")
        try:
            meta, body = parse(text)
        except ValueError as e:
            problems.append(f"{label}: {e}")
            continue
        for k in ENV_SCALARS:
            if not meta.get(k) or isinstance(meta.get(k), list):
                problems.append(f"{label}: missing field {k}")
        for k in ENV_LISTS:
            if not isinstance(meta.get(k), list) or not meta[k]:
                problems.append(f"{label}: missing or empty list {k}")
        if meta.get("slug") and meta["slug"] != f.stem:
            problems.append(f"{label}: slug {meta['slug']!r} does not match the file name")
        if meta.get("status") and meta["status"] not in STATUS:
            problems.append(f"{label}: status must be draft or approved")
        flat = [v for v in meta.values() if isinstance(v, str)] + [i for v in meta.values() if isinstance(v, list) for i in v]
        if meta.get("status") == "approved" and OPEN_VALUES & set(flat):
            problems.append(f"{label}: approved but still has open values {sorted(OPEN_VALUES & set(flat))}")
        # env var lines are checked by value only (their names are long); everything else as written
        scan = "\n".join(l for l in text.split("\n") if not re.match(r"^\s+-\s+[A-Z][A-Z0-9_]*=", l))
        vals = [i.split("=", 1)[1] for i in meta.get("env_vars", []) if "=" in i]
        if SECRET_VALUE.search(scan) or any(SECRET_VALUE.search(v) for v in vals):
            problems.append(f"{label}: looks like it holds a secret value; keep references only")
        lint_banned(label, text, problems)
        env_vars = meta.get("env_vars", [])
        for need in sorted(ENV_REQUIRED_VARS - set(env_vars)):
            problems.append(f"{label}: missing telemetry setting {need}")
        for item in env_vars:
            if not re.fullmatch(r"[A-Z][A-Z0-9_]*=(?:\[\[ [\w.]+ \]\]|\S)+", item):
                problems.append(f"{label}: env var {item!r} must be NAME=value without spaces")
            if item.startswith("OTEL_"):
                problems.append(f"{label}: {item.split('=')[0]} is dropped before the session starts; set it in the setup script, not as a variable")
        host = next((i.split("=", 1)[1] for i in env_vars if i.startswith(ENV_LABEL_VAR + "=")), "")
        if not host:
            problems.append(f"{label}: missing {ENV_LABEL_VAR} (telemetry is labelled per environment)")
        elif host in seen_hosts:
            problems.append(f"{label}: {ENV_LABEL_VAR}={host} is also used by {seen_hosts[host]} (one label per environment)")
        else:
            seen_hosts[host] = label
        setup = meta.get("setup_script", "")
        if isinstance(setup, str) and setup and (not setup.startswith(SETUP_SCRIPT_PREFIX) or len(setup) > 200):
            problems.append(f"{label}: setup_script must be a one-line reference starting '{SETUP_SCRIPT_PREFIX}', never the script itself")
        allow = meta.get("network_allowlist", [])
        for h in sorted(ENV_HOSTS & set(allow)):
            problems.append(f"{label}: telemetry host {h} is allowed by its network secret, not the allowlist")
        if OPEN_VALUES & set(allow):
            problems.append(f"{label}: allowlist must be the live list, not an open value")
        names = set()
        for s in meta.get("secrets", []):
            parts = [p.strip() for p in s.split("|")]
            if len(parts) != 5 or not parts[3].startswith("source:") or not parts[4].startswith("rotation:") or not all(parts):
                problems.append(f"{label}: secret needs 'name | what | mint | source: ... | rotation: ...': {parts[0]!r}")
                continue
            if "type Basic" not in parts[1] or "username" not in parts[1]:
                problems.append(f"{label}: secret {parts[0]} must say 'type Basic' and where its username comes from")
            names.add(parts[0])
            src = parts[3][len("source:"):].strip()
            if src in seen_sources:
                problems.append(f"{label}: secret source {src} is also used by {seen_sources[src]} (one token per environment)")
            seen_sources[src] = label
        for need in sorted(ENV_REQUIRED_SECRETS - names):
            problems.append(f"{label}: missing secret reference {need}")
        envs[meta.get("name", f.stem)] = (label, meta)
    used = {}
    for slug, m in project_meta.items():
        envname = m.get("environment")
        if envname not in envs:
            problems.append(f"{slug}.md: environment {envname!r} has no file in cloud-environments")
            continue
        used.setdefault(envname, set()).add(slug)
        if slug not in envs[envname][1].get("projects", []):
            problems.append(f"{slug}.md: environment {envname!r} does not list this project")
        if not re.fullmatch(r"project=" + re.escape(slug), m.get("telemetry_label", "")):
            problems.append(f"{slug}.md: telemetry_label must be project={slug}")
    for envname, (label, meta) in envs.items():
        for slug in meta.get("projects", []):
            if slug not in project_meta:
                problems.append(f"{label}: lists unknown project {slug!r}")
            elif project_meta[slug].get("environment") != envname:
                problems.append(f"{label}: lists {slug} but that project uses {project_meta[slug].get('environment')!r}")
        # trust boundary: a club project never shares an environment with a homelab project
        kinds = {project_meta[s].get("template") for s in meta.get("projects", []) if s in project_meta}
        if len(kinds) > 1:
            problems.append(f"{label}: mixes projects from different trust boundaries ({sorted(k for k in kinds if k)})")


def lint_banned(label, text, problems):
    for pat in BANNED:
        scrub = text
        for ex in BANNED_EXEMPT:
            scrub = scrub.replace(ex, "")
        if re.search(pat, scrub, re.I if pat.islower() else 0):
            problems.append(f"{label}: blocked term /{pat}/")


def lint(directory):
    d = Path(directory)
    problems, seen_emoji, seen_colour, tmpls, project_meta = [], {}, {}, {}, {}
    # The templates themselves: every required rule present, only known placeholders, nothing banned.
    for tname, rules in TEMPLATES.items():
        try:
            tmpls[tname] = template_text(d, tname)
        except (OSError, ValueError) as e:
            problems.append(f"{tname}: {e}")
            continue
        for name, rx in rules:
            if not re.search(rx, tmpls[tname], re.S):
                problems.append(f"{tname}: missing rule: {name}")
        for name, rx in OLD_WORDING.get(tname, []):
            if re.search(rx, tmpls[tname], re.S):
                problems.append(f"{tname}: stale rule: {name}")
        for k in set(re.findall(r"\[\[\s*([\w.]+)\s*\]\]", tmpls[tname])) - ENV_KEYS - PROJECT_KEYS:
            problems.append(f"{tname}: unknown placeholder [[ {k} ]]")
        lint_banned(tname, tmpls[tname], problems)
    files = sorted(p for p in d.glob("*.md") if not p.name.startswith("_"))
    if not files:
        problems.append("no project files")
    for f in files:
        label = f.name
        try:
            meta, body = parse(f.read_text(encoding="utf-8"))
        except ValueError as e:
            problems.append(f"{label}: {e}")
            continue
        project_meta[f.stem] = meta
        for k in SCALARS:
            if not meta.get(k) or isinstance(meta.get(k), list):
                problems.append(f"{label}: missing field {k}")
        if not meta.get("telemetry_label"):
            problems.append(f"{label}: missing field telemetry_label")
        for k in LISTS:
            if not isinstance(meta.get(k), list) or not meta[k]:
                problems.append(f"{label}: missing or empty list {k}")
        if meta.get("slug") and meta["slug"] != f.stem:
            problems.append(f"{label}: slug {meta['slug']!r} does not match the file name")
        if meta.get("colour") and meta["colour"] not in COLOURS:
            problems.append(f"{label}: colour {meta['colour']!r} not one of {sorted(COLOURS)}")
        if meta.get("icon_status") and meta["icon_status"] not in ICON_STATUS:
            problems.append(f"{label}: icon_status must be proposed or approved")
        if meta.get("status") and meta["status"] not in STATUS:
            problems.append(f"{label}: status must be draft or approved")
        emoji = meta.get("emoji", "")
        if emoji and not meta.get("display_name", "").startswith(emoji):
            problems.append(f"{label}: display_name must start with the emoji")
        for val, seen, what in ((emoji, seen_emoji, "emoji"), (meta.get("colour"), seen_colour, "colour")):
            if val:
                if val in seen:
                    problems.append(f"{label}: {what} {val} already used by {seen[val]}")
                seen[val] = label
        secs = sections(body)
        if "What do you want to work on" not in secs or not secs["What do you want to work on"]:
            problems.append(f"{label}: missing section 'What do you want to work on'")
        # a project may only carry open values (to-confirm, none-yet) while it is a draft
        flat = [v for k, v in meta.items() if isinstance(v, str)] + [i for v in meta.values() if isinstance(v, list) for i in v]
        if meta.get("status") == "approved" and OPEN_VALUES & set(flat):
            problems.append(f"{label}: approved but still has open values {sorted(OPEN_VALUES & set(flat))}")
        lint_banned(label, body + "\n" + "\n".join(flat), problems)
        tname = meta.get("template")
        if tname == "own":
            instr = secs.get("Project instructions", "")
            if not instr:
                problems.append(f"{label}: template: own needs a 'Project instructions' section")
            for term in HOMELAB_TERMS:
                if term in instr or term in secs.get("What do you want to work on", ""):
                    problems.append(f"{label}: own-setup project mentions homelab term {term!r}")
            if "homelab-infra" in " ".join(meta.get("repos", [])):
                problems.append(f"{label}: own-setup project lists a homelab repo")
        elif tname in TEMPLATES:
            if tname not in tmpls:
                continue
            rendered = render_text(tmpls[tname], meta, secs)
            if "Standing rules" not in secs:
                problems.append(f"{label}: missing section 'Standing rules'")
            for name, rx in TEMPLATES[tname]:
                if not re.search(rx, rendered, re.S):
                    problems.append(f"{label}: rendered instructions miss rule: {name}")
            for k in set(re.findall(r"\[\[\s*([\w.]+)\s*\]\]", rendered)) - ENV_KEYS:
                problems.append(f"{label}: unresolved placeholder [[ {k} ]]")
            lint_banned(label + " (rendered)", rendered, problems)
            repos = " ".join(meta.get("repos", []))
            if tname == "_template.md" and "homelab-infra" not in repos:
                problems.append(f"{label}: repos must include MichaelHeaton/homelab-infra (Agent Author PR lives there)")
            if tname == "_template-club.md":
                if meta.get("workspace_suite") not in WORKSPACE_SUITES:
                    problems.append(f"{label}: workspace_suite must be one of {sorted(WORKSPACE_SUITES)}")
                for term in HOMELAB_TERMS:
                    if term in rendered:
                        problems.append(f"{label}: club instructions mention homelab term {term!r}")
        elif tname:
            problems.append(f"{label}: template must be one of {sorted(TEMPLATES)} or own")
    lint_environments(d.parent / "cloud-environments", project_meta, problems)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("lint", "render"):
        p = sub.add_parser(name)
        p.add_argument("--dir", default=str(DEFAULT_DIR))
        if name == "render":
            p.add_argument("slug")
            p.add_argument("--ticket-url", required=True, help="base such as https://tracker.example/tickets/")
    a = ap.parse_args(argv)
    if a.cmd == "lint":
        probs = lint(a.dir)
        for p in probs:
            print("FAIL " + p)
        if not probs:
            print("OK: claude project profiles pass")
        return 1 if probs else 0
    probs = lint(a.dir)
    if probs:
        print("\n".join("FAIL " + p for p in probs), file=sys.stderr)
        return 1
    meta, body = parse((Path(a.dir) / f"{a.slug}.md").read_text(encoding="utf-8"))
    secs = sections(body)
    if meta["template"] == "own":
        print(secs["Project instructions"])
    else:
        print(render_text(template_text(a.dir, meta["template"]), meta, secs, a.ticket_url))
    return 0


if __name__ == "__main__":
    sys.exit(main())
