#!/usr/bin/env bash
# Run one headless `claude -p` role against one ticket, with only that ticket's repo checked out.
# Design: docs/design/headless-runner.md (LAB-1288). Never use the Claude Code GitHub Action:
# the monthly API credit terms exclude it. Never sign the runner in with a plan login.
#
# Usage: scripts/run-headless-role.sh --ticket DEMO-121 --repo MichaelHeaton/nexus-sandbox \
#          [--role coder] [--skills-sha <sha>] [--model <id>] [--budget-usd 5] [--dry-run]
#
# Environment (all values come from the runner's own configuration, never from this repo):
#   RUN_MODE            gateway (default) or direct
#   GATEWAY_BASE_URL    gateway origin for the model route            (gateway mode)
#   GATEWAY_MCP_URL     the gateway's single MCP endpoint              (gateway mode)
#   GATEWAY_TOKEN_CMD   command that prints a short-lived sign-in token (gateway mode)
#   VAULT_KEY_CMD       command that prints the API key from Vault     (direct mode, host)
#   ANTHROPIC_API_KEY_FILE  file holding the key, mounted from a secret   (direct mode, Kubernetes Job)
#   REPO_TOKEN_CMD      command that prints a read-only token scoped to ONE repo, given "owner/name" as $1
#   GIT_HOST            git host name, e.g. github.com
#   PAUSE_CHECK_CMD     exits 0 only when the coordinator-paused label is NOT set on NEXUS-1891
#   TERRARIUM_OTEL_ENV  optional file of OTEL_* settings to source (Agent Terrarium)
#   RUN_ROOT            parent directory for per-run working copies (default /var/tmp/headless-runs)
set -euo pipefail
set +x   # never trace: the key and tokens pass through this script

ALLOWED_TICKET_PREFIX="DEMO-"                  # rules/coordinator-agent-rules.md rule 1
ALLOWED_REPO="MichaelHeaton/nexus-sandbox"     # raising this scope is a pinned-version change the owner approves
SKILLS_REPO="MichaelHeaton/skills"

ticket="" repo="" role="coder" skills_sha="" model="" budget="5" dry=0
while [ $# -gt 0 ]; do
  case "$1" in
    --ticket) ticket="$2"; shift 2;;
    --repo) repo="$2"; shift 2;;
    --role) role="$2"; shift 2;;
    --skills-sha) skills_sha="$2"; shift 2;;
    --model) model="$2"; shift 2;;
    --budget-usd) budget="$2"; shift 2;;
    --dry-run) dry=1; shift;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done

die() { echo "run-headless-role: $*" >&2; exit 1; }
[ -n "$ticket" ] && [ -n "$repo" ] || die "--ticket and --repo are required"
[[ "$ticket" =~ ^[A-Z]+-[0-9]+$ ]] || die "ticket reference looks wrong: $ticket"
[[ "$role" =~ ^[a-z-]+$ ]] || die "role name looks wrong: $role"
[[ "$ticket" == ${ALLOWED_TICKET_PREFIX}* ]] || die "ticket $ticket is outside scope (only ${ALLOWED_TICKET_PREFIX}* until the owner approves)"
[ "$repo" = "$ALLOWED_REPO" ] || die "repo $repo is outside scope (only $ALLOWED_REPO until the owner approves)"

mode="${RUN_MODE:-gateway}"
case "$mode" in gateway|direct) ;; *) die "RUN_MODE must be gateway or direct";; esac
for v in GIT_HOST REPO_TOKEN_CMD PAUSE_CHECK_CMD; do [ -n "${!v:-}" ] || die "$v is not set"; done
if [ "$mode" = gateway ]; then
  for v in GATEWAY_BASE_URL GATEWAY_MCP_URL GATEWAY_TOKEN_CMD; do [ -n "${!v:-}" ] || die "$v is not set"; done
else
  [ -n "${VAULT_KEY_CMD:-}" ] || [ -n "${ANTHROPIC_API_KEY_FILE:-}" ] || die "set VAULT_KEY_CMD or ANTHROPIC_API_KEY_FILE"
fi

# Kill switch: read before anything is checked out or any secret is fetched.
if ! bash -c "$PAUSE_CHECK_CMD" >/dev/null 2>&1; then
  echo "run-headless-role: kill switch set (coordinator-paused) or check failed; nothing started"; exit 3
fi

if [ "$dry" = 1 ]; then
  echo "dry run: would run role=$role ticket=$ticket repo=$repo mode=$mode model=${model:-default} budget=\$$budget skills=${skills_sha:-main}"
  echo "dry run: no secret read, nothing cloned, no model call"; exit 0
fi

# One private directory per run. Nothing else is visible to the agent.
run_id="$(date -u +%Y%m%dT%H%M%SZ)-$ticket-$role"
run_dir="$(mktemp -d "${RUN_ROOT:-/var/tmp/headless-runs}/$run_id.XXXXXX" 2>/dev/null || { mkdir -p "${RUN_ROOT:-/var/tmp/headless-runs}"; mktemp -d "${RUN_ROOT:-/var/tmp/headless-runs}/$run_id.XXXXXX"; })"
chmod 700 "$run_dir"
cleanup() { rm -rf "$run_dir"; }
trap cleanup EXIT

work="$run_dir/work"; skills="$run_dir/skills"; cfg="$run_dir/claude-config"
mkdir -p "$work" "$skills" "$cfg"

clone() {  # clone <owner/name> <dest> [sha]  using a token scoped to that one repo, via a throwaway askpass helper
  local r="$1" dest="$2" sha="${3:-}" tok askpass
  tok="$(bash -c "$REPO_TOKEN_CMD" _ "$r")" || die "could not get a token for $r"
  askpass="$run_dir/askpass-$(basename "$r").sh"
  printf '#!/bin/sh\necho "%s"\n' "$tok" > "$askpass"; chmod 700 "$askpass"
  GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 git clone --quiet "https://x-access-token@${GIT_HOST}/$r.git" "$dest"
  [ -z "$sha" ] || git -C "$dest" checkout --quiet "$sha"
  rm -f "$askpass"; unset tok
}
clone "$repo" "$work"
clone "$SKILLS_REPO" "$skills" "$skills_sha"
skills_version="$(git -C "$skills" rev-parse HEAD)"
git -C "$work" remote remove origin   # the agent holds no remote and no push credential
role_file="$skills/roles/$role.md"
[ -f "$role_file" ] || die "no such role file: roles/$role.md at $skills_version"

# Billing guard: an empty config dir means no plan login can exist, so usage bills as API-key (Agent SDK) usage.
export CLAUDE_CONFIG_DIR="$cfg"
unset CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY ANTHROPIC_BASE_URL ANTHROPIC_CUSTOM_HEADERS
mcp="$run_dir/mcp.json"; umask 077

if [ "$mode" = gateway ]; then
  tok="$(bash -c "$GATEWAY_TOKEN_CMD")" || die "could not get a gateway sign-in token"
  export ANTHROPIC_BASE_URL="$GATEWAY_BASE_URL"
  export ANTHROPIC_AUTH_TOKEN="$tok"                       # sent as Bearer; the gateway adds the Console key itself
  export ANTHROPIC_CUSTOM_HEADERS="x-llm-provider: anthropic"
  jq -n --arg url "$GATEWAY_MCP_URL" --arg t "$tok" \
    '{mcpServers:{iris:{type:"http",url:$url,headers:{Authorization:("Bearer "+$t)}}}}' > "$mcp"
  unset tok
else
  if [ -n "${ANTHROPIC_API_KEY_FILE:-}" ]; then
    ANTHROPIC_API_KEY="$(tr -d '\r\n[:space:]' < "$ANTHROPIC_API_KEY_FILE")" || die "could not read the API key file"
  else
    ANTHROPIC_API_KEY="$(bash -c "$VAULT_KEY_CMD")" || die "could not read the API key"
  fi
  export ANTHROPIC_API_KEY
  unset ANTHROPIC_API_KEY_FILE
  [ -n "$ANTHROPIC_API_KEY" ] || die "API key was empty"
  jq -n '{mcpServers:{}}' > "$mcp"
fi

# Telemetry: Agent Terrarium OTel settings, plus the run labels so Loki can group by role, ticket and version.
if [ -n "${TERRARIUM_OTEL_ENV:-}" ] && [ -f "$TERRARIUM_OTEL_ENV" ]; then set -a; . "$TERRARIUM_OTEL_ENV"; set +a; fi
export OTEL_RESOURCE_ATTRIBUTES="${OTEL_RESOURCE_ATTRIBUTES:+$OTEL_RESOURCE_ATTRIBUTES,}agent.role=$role,agent.ticket=$ticket,agent.skills_version=$skills_version,agent.run_id=$run_id"

prompt="Ticket: $ticket
Run: $run_id
Role file version (skills commit): $skills_version
Your working copy is the current directory; it has no remote. The role and rules are in $skills (read only).
Follow roles/$role.md and rules/coordinator-agent-rules.md exactly as written."

cd "$work"
args=(-p "$prompt" --output-format json --no-session-persistence
      --append-system-prompt "$(cat "$role_file" "$skills/rules/coordinator-agent-rules.md")"
      --mcp-config "$mcp" --strict-mcp-config
      --add-dir "$skills" --permission-mode acceptEdits
      --disallowedTools "WebFetch" "WebSearch"
      --max-budget-usd "$budget")
[ -z "$model" ] || args+=(--model "$model")

echo "run-headless-role: starting $run_id role=$role repo=$repo mode=$mode skills=$skills_version"
set +e
claude "${args[@]}" > "$run_dir/result.json" 2> "$run_dir/stderr.log"
code=$?
set -e
# Print only the result text and usage; the raw transcript stays in the run directory and is deleted on exit.
jq -r '{is_error, result, total_cost_usd, usage}' "$run_dir/result.json" 2>/dev/null || cat "$run_dir/stderr.log" >&2
echo "run-headless-role: finished $run_id exit=$code"
exit "$code"
