#!/usr/bin/env bash
# OpenCode v2, official build -> ~/.opencode/bin/opencode, linked into ~/.local/bin.
# npm's opencode-ai is still v1, which setup/opencode_setup.py does not support.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
have opencode || run_installer bash https://opencode.ai/install --no-modify-path
if [ -x ~/.opencode/bin/opencode ] && [ ! -e ~/.local/bin/opencode ]; then
  mkdir -p ~/.local/bin
  ln -s ~/.opencode/bin/opencode ~/.local/bin/opencode
fi
opencode --version
