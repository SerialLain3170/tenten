#!/usr/bin/env bash
# herdr (https://herdr.dev), terminal workspace manager for coding agents
# -> ~/.local/bin/herdr. Then adds herdr's hook to each supported agent found.
# Run again after installing another agent. Update herdr with: herdr update
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
have herdr || run_installer sh https://herdr.dev/install.sh
herdr --version

status=$(herdr integration status)
for pair in claude:claude codex:codex agy:antigravity-cli opencode:opencode; do
  cli=${pair%%:*} name=${pair#*:}
  command -v "$cli" >/dev/null 2>&1 || continue
  if grep -q "^$name: current" <<<"$status"; then
    echo "$name integration is current"
    continue
  fi
  # herdr expects these directories, which the agents create on first start.
  case $cli in
    claude) mkdir -p "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" ;;
    codex) mkdir -p "${CODEX_HOME:-$HOME/.codex}" ;;
    agy) mkdir -p ~/.gemini/config ;;
    opencode) mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/opencode" ;;
  esac
  herdr integration install "$name"
done
