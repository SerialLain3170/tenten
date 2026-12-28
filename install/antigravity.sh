#!/usr/bin/env bash
# Antigravity CLI, official build -> ~/.local/bin/agy. Needs glibc. Updates itself.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
have agy || run_installer bash https://antigravity.google/cli/install.sh
agy --version
