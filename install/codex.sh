#!/usr/bin/env bash
# Codex CLI, official standalone build -> ~/.local/bin/codex. No Node needed.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
have codex || CODEX_NON_INTERACTIVE=1 run_installer sh https://chatgpt.com/codex/install.sh
codex --version
