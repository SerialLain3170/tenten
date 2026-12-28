# Shared by install/*.sh. Source it; do not run it.
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

# have NAME: report and succeed when NAME is already installed.
have() {
  command -v "$1" >/dev/null 2>&1 || return 1
  echo "$1 already installed: $(command -v "$1")"
}

# run_installer SHELL URL [ARGS...]: download completely, then run.
# Unlike "curl | sh", a dropped connection cannot run half a script.
run_installer() (
  shell=$1 url=$2
  shift 2
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  curl -fsSL --retry 3 --connect-timeout 15 "$url" -o "$script"
  if [ "$(head -c 2 "$script")" != '#!' ]; then
    echo "Not a script: $url" >&2
    exit 1
  fi
  "$shell" "$script" "$@"
)
