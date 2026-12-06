#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Gate G1b (real-session gate): one run of one G1 case as a plain `claude -p` session.
#   CUPID_EVAL_KEY_FILE=<key file> evals/g1b/run.sh <case> <with|without> <n> <out dir> [--dry-run]
# Each run gets a fresh clone at the G1 pin, a fresh HOME and CLAUDE_CONFIG_DIR, a sandboxed
# shell (settings below), and the repository's AGENTS.md files as a normal session loads them.
# The run's files stay in the directory named in <out>/<case>/<arm>-<n>.root until collected.
set -euo pipefail
case_name=$1; arm=$2; n=$3; out=$4; dry=${5:-}
evals="$(cd "$(dirname "$0")/.." && pwd)"
case_dir="$evals/real/$case_name"
pin=567e4d458b59b83ac9b19088a43a2853094c6df1
src="${G1B_SRC:-$HOME/develop/agent-framework}"
plugin="${G1B_PLUGIN:-$HOME/develop/g1b/plugin}"
uv="$(command -v "${G1_UV:-uv}")"
claude_bin="$(command -v claude)"
case "$arm" in with|without) ;; *) echo "arm must be with or without" >&2; exit 2 ;; esac
[ -n "$dry" ] || : "${CUPID_EVAL_KEY_FILE:?set CUPID_EVAL_KEY_FILE}"
mkdir -p "$out/$case_name"
base="$(cd "$out/$case_name" && pwd)/$arm-$n"

# No arm name in any path the agent can see. Runs live under the user's home, which the sandbox hides as a
# whole (a later run's directory stays hidden too, which a hidden /tmp does not guarantee).
runs="${G1B_RUNS:-$HOME/.cache/g1b-runs}"
mkdir -p "$runs"
root="$(mktemp -d "$runs/af.XXXXXX")"
# Claude's temporary directory, private to the run. It must be a short path: for a long one, sandboxed
# commands get a shared fallback $TMPDIR instead.
tmpd="$(mktemp -d /tmp/g1t.XXXXXX)"
echo "$root" > "$base.root"
repo="$root/repo"; home="$root/home"; cfg="$root/cfg"
mkdir -p "$home" "$cfg" "$root/bin"
# The pinned uv goes into the run directory: the sandbox hides the user's home folders it may live in.
cp "$uv" "$root/bin/uv"
git clone -q --depth 1 "file://$src" "$repo"
test "$(git -C "$repo" rev-parse HEAD)" = "$pin"

spec="$case_dir/reference/spec.json"
lang="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["lang"])' "$spec")"
# One environment for the restore below and for the run: NuGet's up-to-date check compares config paths,
# so a restore made with another HOME is redone during the run, and its vulnerability audit needs network.
run_env=(env -i
  PATH="$root/bin:$HOME/.dotnet:$(dirname "$claude_bin"):/usr/local/bin:/usr/bin:/bin"
  HOME="$home" CLAUDE_CONFIG_DIR="$cfg" CLAUDE_CODE_TMPDIR="$tmpd" LANG=C.UTF-8 TERM=dumb
  DOTNET_ROOT="$HOME/.dotnet" NUGET_PACKAGES="$HOME/.nuget/packages" DOTNET_CLI_HOME="$home"
  DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1
  MSBUILDDISABLENODEREUSE=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 UseSharedCompilation=false
  UV_CACHE_DIR="$root/uv-cache" UV_PYTHON_INSTALL_DIR="$HOME/.local/share/uv/python"
  UV_NO_SYNC=1 UV_PYTHON_DOWNLOADS=never
  DISABLE_AUTOUPDATER=1 BASH_DEFAULT_TIMEOUT_MS=600000 BASH_MAX_TIMEOUT_MS=1200000
  CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1)
prep_start=$SECONDS
if [ "$lang" = dotnet ]; then
  for p in $(python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print(s["project"], s["test_project"])' "$spec"); do
    (cd "$repo/dotnet" && "${run_env[@]}" dotnet restore "$p" -v q -nologo > /dev/null)
  done
else
  # The prep may use your uv cache: copies, not hard links, so a change inside the clone cannot reach the cache.
  (cd "$repo/python" && UV_LINK_MODE=copy "$uv" sync -q --no-default-groups --package agent-framework-hosting-telegram \
    && UV_LINK_MODE=copy "$uv" pip install -q pytest==9.2.0 pytest-asyncio==1.5.0 pytest-timeout==2.4.0 opentelemetry-sdk==1.45.2)
fi
mkdir -p "$root/uv-cache"
echo "prep_seconds $((SECONDS - prep_start))" > "$base.meta"

python3 - "$cfg/settings.json" "$repo" "$home" "$root/uv-cache" "$HOME" "$root" "${CUPID_EVAL_KEY_FILE:-}" "$tmpd" <<'PY'
import glob, json, os, sys
path, repo, home, uv_cache, user_home, root, key_file, tmpd = sys.argv[1:]
# Every Bash command runs in the sandbox: writes only to the clone, the run's home and the run's uv cache;
# network only to the NuGet feed and the .NET SDK update host (a .NET build reaches both even when the
# packages are cached); no unsandboxed retry.
# Unix sockets are allowed because MSBuild nodes and `dotnet test` talk over them; blocked, each build
# waits about ten minutes and fails. That opens every socket the sandbox can see: under /run (on WSL2 the
# interop socket that starts Windows programs, the user's systemd and D-Bus sessions) and under /tmp
# (terminal multiplexers, editor servers, other Claude sessions). So the sandbox sees only what a run needs.
def hide_except(parent, keep):
    # Every entry of `parent` except `keep`; for a kept path below `parent`, hide its siblings at each level.
    out = []
    for p in glob.glob(parent + "/*") + glob.glob(parent + "/.*"):
        inside = [k for k in keep if k == p or k.startswith(p + "/")]
        if not inside:
            out.append(p)
        elif p not in inside:
            out += hide_except(p, inside)
    return out
need = [user_home + "/.dotnet", user_home + "/.nuget/packages", user_home + "/.local/share/uv/python"]
keep_run = ["/run/shm", "/run/lock"]
# Whole directories are hidden and only what a run needs is re-opened. In the user's home, entries created
# later stay hidden; in /tmp and /run they do not (observed), and mounts below a hidden directory can stay
# visible (as the drives under /mnt do), so each existing entry there is also hidden by name. Claude's
# temporary directory is a private directory in /tmp (CLAUDE_CODE_TMPDIR); every other /tmp entry is hidden.
deny_read = ["/tmp", "/run", user_home] + sorted(glob.glob("/mnt/*"))
deny_read += hide_except("/run", keep_run) + hide_except(user_home, need + [root]) + hide_except("/tmp", [tmpd])
if key_file:
    deny_read.append(os.path.dirname(os.path.abspath(key_file)))
deny_read = sorted(set(deny_read))
allow_read = [root, tmpd] + keep_run + need
# The file tools run outside the sandbox and follow these rules. A bare `Read` or `Edit` rule would allow
# every path, so Read (which also covers Grep and Glob) is allowed only in the run's directories and Edit
# (which also covers Write; a `Write(path)` rule never matches) only in the clone; anything else asks for
# approval, which a headless run denies. Explicit denies add /proc (the Claude process's own environment
# holds the API key) and the paths the sandbox hides.
allow = ["Skill", "Bash", f"Read(/{root}/**)", f"Read(/{tmpd}/**)", f"Edit(/{repo}/**)"]
# A deny rule wins over an allow rule, so the home (which holds the run) is denied entry by entry.
# The same holds for /tmp (which holds the run's temporary directory).
roots = ["/root", "/mnt", "/run", "/proc"] + [p for p in deny_read if p not in (user_home, "/tmp")]
deny = [f"{t}(/{d}/**)" for t in ("Read", "Edit") for d in sorted(set(roots))]
json.dump({
    "sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True,
                "autoAllowBashIfSandboxed": True,
                "filesystem": {"allowWrite": [home, uv_cache], "denyRead": deny_read, "allowRead": allow_read},
                "network": {"allowedDomains": ["api.nuget.org", "builds.dotnet.microsoft.com"],
                            "allowAllUnixSockets": True}},
    "permissions": {"allow": allow, "deny": deny},
}, open(path, "w"), indent=1)
PY

prompt="$(awk 'f; /^---$/{c++; if (c==2) f=1}' "$case_dir/prompt.md" | sed '/./,$!d')"
plugin_args=()
[ "$arm" = with ] && plugin_args=(--plugin-dir "$plugin")
if [ -n "$dry" ]; then
  key=dry; cmd=(bash -c 'claude --version; command -v dotnet uv; env | sort | grep -v -i key | head -40')
else
  key="$(tr -d '[:space:]' < "$CUPID_EVAL_KEY_FILE")"
  cmd=("$claude_bin" -p --model claude-opus-5-5 --output-format stream-json --verbose --max-turns 60
       --permission-prompts none --strict-mcp-config "${plugin_args[@]}"
       --tools Read Grep Glob Write Edit Skill Bash)
fi
cd "$repo"
start=$SECONDS
set +e
printf '%s' "$prompt" | timeout 1800 "${run_env[@]}" ANTHROPIC_API_KEY="$key" UV_OFFLINE=1 \
  "${cmd[@]}" > "$base.jsonl" 2> "$base.stderr"
code=$?
set -e
echo "exit $code" >> "$base.meta"
echo "run_seconds $((SECONDS - start))" >> "$base.meta"
# The session transcript records attached files (AGENTS.md), which stream-json does not show.
find "$cfg/projects" -name "*.jsonl" -exec cat {} + > "$base.session.jsonl" 2> /dev/null || true
rm -rf "$tmpd"
