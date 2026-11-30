#!/usr/bin/env bash
# Run one headless `claude -p` role against one ticket, with only that ticket's repo checked out.
# Design: docs/design/headless-runner.md (LAB-1288). Never use the Claude Code GitHub Action:
# the monthly API credit terms exclude it. Never sign the runner in with a plan login.
#
# Usage: scripts/run-headless-role.sh --ticket DEMO-121 --repo MichaelHeaton/nexus-sandbox \
#          [--role coder] [--skills-sha <sha>] [--model <id>] [--budget-usd 5] [--dry-run]
#        scripts/run-headless-role.sh --role pr-reviewer --repo MichaelHeaton/skills --pr 51 \
#          --tool-set tool-set-pr-reviewer.json [--allow-repo MichaelHeaton/skills] [--ticket LAB-1632] ...
#
# Role pr-reviewer (LAB-1632):
#   --pr N | owner/name#N[@<40-hex sha>]   required, and refused for any other role. The repo comes from --repo, or
#                                          from the long form (both given: they must match).
#   --tool-set FILE   required: JSON with "role": "pr-reviewer" and string lists "allow" and "deny", passed to
#                     claude -p as --allowedTools and --disallowedTools; permission mode default, so anything not
#                     allowed is refused.
#   --allow-repo owner/name   optional confirmation of the one repo the run may read; must equal the run's repo.
#                     It never widens scope past REVIEWER_REPOS.
#   Scope is REVIEWER_REPOS below instead of DEMO-*/nexus-sandbox; --ticket is optional and any ticket space.
#   The prompt is the fenced text block of profiles/routines/pr-reviewer.md at the pinned skills commit (the source
#   of truth, never a copy), with the PR reference passed in as the routine-fire-payload.
#
# Exit codes: 0 ok (or skipped: the PR head moved past --pr's @sha), 1 setup error, 2 bad argument, 3 kill switch,
#   5 the API key was rejected by the API; otherwise claude's own exit code.
# After every model run it prints one fixed line for the launcher to read (the effort entry is written from it):
#   run-headless-role: usage run=<id> role=<role> ticket=<ref|-> pr=<owner/name#N|-> tokens_in=<n> tokens_out=<n> cost_usd=<x>
#   tokens_in counts input_tokens + cache_creation_input_tokens + cache_read_input_tokens from the JSON result.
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

# Coordinator and test roles (coder and the rest): the DEMO/sandbox fence of rules/coordinator-agent-rules.md rule 1,
# kept until the owner approves real tickets (LAB-1288, docs/design/skills-repo-structure.md). Raising it is a
# pinned-version change the owner approves.
ALLOWED_TICKET_PREFIX="DEMO-"
ALLOWED_REPO="MichaelHeaton/nexus-sandbox"
# Role pr-reviewer only (LAB-1632): the reviewer repos. The reviewer writes nothing but its PR Review Post dispatch.
REVIEWER_ROLE="pr-reviewer"
REVIEWER_REPOS=" MichaelHeaton/homelab-infra MichaelHeaton/iris MichaelHeaton/nexus MichaelHeaton/skills MichaelHeaton/platform-bootstrap MichaelHeaton/agent-terrarium MichaelHeaton/nexus-sandbox MichaelHeaton/agentic-workspace MichaelHeaton/homelab-dispatch MichaelHeaton/nexus-infra MichaelHeaton/nexus-edge "
SKILLS_REPO="MichaelHeaton/skills"

ticket="" repo="" role="coder" skills_sha="" model="" budget="5" dry=0 pr="" tool_set="" allow_repo=""
need() { [ $# -ge 2 ] && [ -n "$2" ] || { echo "missing value for $1" >&2; exit 2; }; }
while [ $# -gt 0 ]; do
  case "$1" in
    --ticket) need "$@"; ticket="$2"; shift 2;;
    --repo) need "$@"; repo="$2"; shift 2;;
    --role) need "$@"; role="$2"; shift 2;;
    --skills-sha) need "$@"; skills_sha="$2"; shift 2;;
    --model) need "$@"; model="$2"; shift 2;;
    --budget-usd) need "$@"; budget="$2"; shift 2;;
    --pr) need "$@"; pr="$2"; shift 2;;
    --tool-set) need "$@"; tool_set="$2"; shift 2;;
    --allow-repo) need "$@"; allow_repo="$2"; shift 2;;
    --dry-run) dry=1; shift;;
    *) echo "unknown argument: $1" >&2; exit 2;;
  esac
done

die() { echo "run-headless-role: $*" >&2; exit 1; }
bad() { echo "run-headless-role: $*" >&2; exit 2; }
repo_re='^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$'
[[ "$role" =~ ^[a-z-]+$ ]] || die "role name looks wrong: $role"
[ -z "$ticket" ] || [[ "$ticket" =~ ^[A-Z]+-[0-9]+$ ]] || die "ticket reference looks wrong: $ticket"
[ -z "$budget" ] || [[ "$budget" =~ ^[0-9]+(\.[0-9]+)?$ ]] || bad "--budget-usd must be a number"

pr_num="" pr_sha="" pr_ref=""
if [ "$role" = "$REVIEWER_ROLE" ]; then
  [ -n "$pr" ] || bad "role $REVIEWER_ROLE needs --pr N or --pr owner/name#N[@sha]"
  if [[ "$pr" =~ ^[1-9][0-9]*$ ]]; then
    pr_num="$pr"
  elif [[ "$pr" =~ ^([A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+)#([1-9][0-9]*)(@([0-9a-f]{40}))?$ ]]; then
    pr_repo="${BASH_REMATCH[1]}" pr_num="${BASH_REMATCH[2]}" pr_sha="${BASH_REMATCH[4]}"
    [ -z "$repo" ] || [ "$repo" = "$pr_repo" ] || bad "--pr names $pr_repo but --repo is $repo"
    repo="$pr_repo"
  else
    bad "--pr must be N or owner/name#N[@<40-hex sha>]: $pr"
  fi
  [ -n "$repo" ] || bad "role $REVIEWER_ROLE needs --repo, or the owner/name#N form of --pr"
  [[ "$repo" =~ $repo_re ]] || bad "--repo must look like owner/name"
  [[ "$REVIEWER_REPOS" == *" $repo "* ]] || bad "repo $repo is outside the reviewer scope:$REVIEWER_REPOS"
  if [ -n "$allow_repo" ]; then
    [[ "$allow_repo" =~ $repo_re ]] || bad "--allow-repo must look like owner/name"
    [ "$allow_repo" = "$repo" ] || bad "--allow-repo $allow_repo is not the run's repo $repo; it confirms that one repo and never widens scope"
  fi
  [ -n "$tool_set" ] || bad "role $REVIEWER_ROLE needs --tool-set FILE"
  [ -f "$tool_set" ] || bad "tool set file not found: $tool_set"
  jq -e --arg r "$role" '.role == $r
      and (.allow | type == "array" and length > 0 and all(type == "string" and test("^[A-Za-z0-9_.:*()/ -]+$")))
      and ((.deny // []) | type == "array" and all(type == "string" and test("^[A-Za-z0-9_.:*()/ -]+$")))' \
    "$tool_set" >/dev/null 2>&1 || bad "tool set $tool_set is not valid: needs \"role\": \"$role\", a non-empty \"allow\" list and a \"deny\" list of tool names"
  pr_ref="$repo#$pr_num"
else
  [ -z "$pr$tool_set$allow_repo" ] || bad "--pr, --tool-set and --allow-repo are only for role $REVIEWER_ROLE"
  [ -n "$ticket" ] && [ -n "$repo" ] || die "--ticket and --repo are required"
  [[ "$ticket" == ${ALLOWED_TICKET_PREFIX}* ]] || die "ticket $ticket is outside scope (only ${ALLOWED_TICKET_PREFIX}* until the owner approves)"
  [ "$repo" = "$ALLOWED_REPO" ] || die "repo $repo is outside scope (only $ALLOWED_REPO until the owner approves)"
fi

mode="${RUN_MODE:-gateway}"
case "$mode" in gateway|direct) ;; *) die "RUN_MODE must be gateway or direct";; esac
for v in GIT_HOST REPO_TOKEN_CMD PAUSE_CHECK_CMD; do [ -n "${!v:-}" ] || die "$v is not set"; done
if [ "$mode" = gateway ]; then
  for v in GATEWAY_BASE_URL GATEWAY_MCP_URL GATEWAY_TOKEN_CMD; do [ -n "${!v:-}" ] || die "$v is not set"; done
else
  [ -n "${VAULT_KEY_CMD:-}" ] || [ -n "${ANTHROPIC_API_KEY_FILE:-}" ] || die "no API key configured: set VAULT_KEY_CMD or ANTHROPIC_API_KEY_FILE; nothing started, nothing posted"
fi

# Kill switch: read before anything is checked out or any secret is fetched.
if ! bash -c "$PAUSE_CHECK_CMD" >/dev/null 2>&1; then
  echo "run-headless-role: kill switch set (coordinator-paused) or check failed; nothing started"; exit 3
fi

if [ "$dry" = 1 ]; then
  echo "dry run: would run role=$role ticket=${ticket:--} repo=$repo mode=$mode model=${model:-default} budget=\$$budget skills=${skills_sha:-main}"
  if [ "$role" = "$REVIEWER_ROLE" ]; then
    echo "dry run: pr=$pr_ref head=${pr_sha:-current} prompt=profiles/routines/$REVIEWER_ROLE.md allow=$(jq -r '.allow | join(",")' "$tool_set") deny=$(jq -r '(.deny // []) | join(",")' "$tool_set")"
  fi
  echo "dry run: no secret read, nothing cloned, no model call"; exit 0
fi

# One private directory per run. Nothing else is visible to the agent.
run_id="$(date -u +%Y%m%dT%H%M%SZ)-${ticket:-pr$pr_num}-$role"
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
if [ "$role" = "$REVIEWER_ROLE" ]; then
  # Check out the PR head before the remote goes. A head past the sha we were started for has its own review run.
  tok="$(bash -c "$REPO_TOKEN_CMD" _ "$repo")" || die "could not get a token for $repo"
  askpass="$run_dir/askpass-pr.sh"; printf '#!/bin/sh\necho "%s"\n' "$tok" > "$askpass"; chmod 700 "$askpass"; unset tok
  GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 git -C "$work" fetch --quiet origin "pull/$pr_num/head" || die "could not fetch $pr_ref"
  rm -f "$askpass"
  head="$(git -C "$work" rev-parse FETCH_HEAD)"
  if [ -n "$pr_sha" ] && [ "$head" != "$pr_sha" ]; then
    echo "run-headless-role: $pr_ref head is $head, not $pr_sha; a newer push has its own review. Skipped, nothing posted"; exit 0
  fi
  git -C "$work" checkout --quiet --detach "$head"
  pr_sha="$head"
  role_file="$skills/profiles/routines/$REVIEWER_ROLE.md"
  [ -f "$role_file" ] || die "no prompt file profiles/routines/$REVIEWER_ROLE.md at $skills_version"
  # The fenced text block under "## Prompt" is the routine prompt (the source of truth from LAB-1612), used as is.
  routine_prompt="$(awk '/^## Prompt/{p=1; next} p && /^```text$/{f=1; next} f && /^```$/{exit} f' "$role_file")"
  [ -n "$routine_prompt" ] || die "no fenced text prompt in profiles/routines/$REVIEWER_ROLE.md at $skills_version"
else
  role_file="$skills/roles/$role.md"
  [ -f "$role_file" ] || die "no such role file: roles/$role.md at $skills_version"
fi
git -C "$work" remote remove origin   # the agent holds no remote and no push credential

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
    ANTHROPIC_API_KEY="$(tr -d '\r\n[:space:]' < "$ANTHROPIC_API_KEY_FILE")" || die "could not read the API key file; nothing started, nothing posted"
  else
    ANTHROPIC_API_KEY="$(bash -c "$VAULT_KEY_CMD")" || die "could not read the API key; nothing started, nothing posted"
  fi
  export ANTHROPIC_API_KEY
  unset ANTHROPIC_API_KEY_FILE
  [ -n "$ANTHROPIC_API_KEY" ] || die "API key was empty; nothing started, nothing posted"
  jq -n '{mcpServers:{}}' > "$mcp"
fi

# Telemetry: Agent Terrarium OTel settings, plus the run labels so Loki can group by role, ticket and version.
if [ -n "${TERRARIUM_OTEL_ENV:-}" ] && [ -f "$TERRARIUM_OTEL_ENV" ]; then set -a; . "$TERRARIUM_OTEL_ENV"; set +a; fi
export OTEL_RESOURCE_ATTRIBUTES="${OTEL_RESOURCE_ATTRIBUTES:+$OTEL_RESOURCE_ATTRIBUTES,}agent.role=$role,agent.ticket=${ticket:--},agent.skills_version=$skills_version,agent.run_id=$run_id"

cd "$work"
if [ "$role" = "$REVIEWER_ROLE" ]; then
  prompt="$routine_prompt

<routine-fire-payload>
$pr_ref@$pr_sha
</routine-fire-payload>

Run: $run_id
Prompt version (skills commit): $skills_version, profiles/routines/$REVIEWER_ROLE.md
The pull request head is checked out in the current directory; it has no remote."
  mapfile -t allow < <(jq -r '.allow[]' "$tool_set")
  mapfile -t deny < <(jq -r '(.deny // [])[]' "$tool_set")
  args=(-p "$prompt" --output-format json --no-session-persistence
        --mcp-config "$mcp" --strict-mcp-config
        --permission-mode default
        --allowedTools "${allow[@]}"
        --disallowedTools "WebFetch" "WebSearch" "${deny[@]}"
        --max-budget-usd "$budget")
else
  prompt="Ticket: $ticket
Run: $run_id
Role file version (skills commit): $skills_version
Your working copy is the current directory; it has no remote. The role and rules are in $skills (read only).
Follow roles/$role.md and rules/coordinator-agent-rules.md exactly as written."
  args=(-p "$prompt" --output-format json --no-session-persistence
        --append-system-prompt "$(cat "$role_file" "$skills/rules/coordinator-agent-rules.md")"
        --mcp-config "$mcp" --strict-mcp-config
        --add-dir "$skills" --permission-mode acceptEdits
        --disallowedTools "WebFetch" "WebSearch"
        --max-budget-usd "$budget")
fi
[ -z "$model" ] || args+=(--model "$model")

echo "run-headless-role: starting $run_id role=$role repo=$repo${pr_ref:+ pr=$pr_ref@$pr_sha} mode=$mode skills=$skills_version"
set +e
claude "${args[@]}" > "$run_dir/result.json" 2> "$run_dir/stderr.log"
code=$?
set -e
# Print only the result text and usage; the raw transcript stays in the run directory and is deleted on exit.
jq -r '{is_error, result, total_cost_usd, usage}' "$run_dir/result.json" 2>/dev/null || cat "$run_dir/stderr.log" >&2
# One fixed line for the launcher, which writes it to the Iris effort entry (tokens_in, tokens_out, cost).
jq -r --arg run "$run_id" --arg role "$role" --arg t "${ticket:--}" --arg pr "${pr_ref:--}" '
  "run-headless-role: usage run=\($run) role=\($role) ticket=\($t) pr=\($pr)"
  + " tokens_in=\((.usage.input_tokens // 0) + (.usage.cache_creation_input_tokens // 0) + (.usage.cache_read_input_tokens // 0))"
  + " tokens_out=\(.usage.output_tokens // 0) cost_usd=\(.total_cost_usd // 0)"' "$run_dir/result.json" 2>/dev/null \
  || echo "run-headless-role: usage run=$run_id role=$role ticket=${ticket:--} pr=${pr_ref:--} tokens_in=0 tokens_out=0 cost_usd=0"
# A rejected key fails loudly: the model made no call, so nothing was posted.
# Only a run with no model output counts: result.json carries the model's own text, and a run
# that took turns (on a PR that mentions an auth error, say) may have posted before it failed.
failed=0
[ "$code" = 0 ] && [ "$(jq -r '.is_error // false' "$run_dir/result.json" 2>/dev/null)" = false ] || failed=1
no_output=$(jq -r '(.usage.output_tokens // 0) == 0' "$run_dir/result.json" 2>/dev/null || echo true)
if [ "$failed" = 1 ] && [ "$no_output" = true ] \
   && grep -qiE 'invalid (x-)?api[ -]?key|authentication_error|API Error: 401' "$run_dir/result.json" "$run_dir/stderr.log" 2>/dev/null; then
  echo "run-headless-role: the API key was rejected (authentication error); nothing was posted. Check the key for role $role in Vault." >&2
  echo "run-headless-role: finished $run_id exit=5"
  exit 5
fi
echo "run-headless-role: finished $run_id exit=$code"
exit "$code"
