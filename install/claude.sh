#!/usr/bin/env bash
# Claude Code, official native build -> ~/.local/bin/claude. Updates itself.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
have claude || run_installer bash https://claude.ai/install.sh
claude --version
