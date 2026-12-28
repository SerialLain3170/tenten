#!/usr/bin/env bash
# Set up a remote Ubuntu/Debian server. Safe to run again.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: ./build.sh [options]
  --agents LIST    claude,codex,antigravity,opencode (default: all) or none
  --no-herdr       do not install herdr
  --agents-only    skip apt packages, Python, dotfiles, vim and ghq
  --research       also run setup/*.py --apply for the chosen agents
  -h, --help
PYTHON_VERSION overrides the version in .python-version.
EOF
}

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
agents=claude,codex,antigravity,opencode
herdr=1 system=1 research=0
while [ $# -gt 0 ]; do
  case $1 in
    --agents) agents=${2:?--agents needs a list}; shift ;;
    --no-herdr) herdr=0 ;;
    --agents-only) system=0 ;;
    --research) research=1 ;;
    -h|--help) usage; exit ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done
[ "$agents" = none ] && agents=
IFS=, read -ra agents <<<"$agents"
for agent in "${agents[@]}"; do
  case $agent in
    claude|codex|antigravity|opencode) ;;
    *) echo "Unknown agent: $agent" >&2; exit 2 ;;
  esac
done

export PATH="$HOME/.local/bin:$PATH"
failed=()

step() { printf '\n==> %s\n' "$*"; }

# try LABEL COMMAND...: one failed download should not stop the remaining tools.
try() {
  local label=$1
  shift
  step "$label"
  "$@" || { echo "FAILED: $label" >&2; failed+=("$label"); }
}

clone() { [ -d "$2/.git" ] || git clone --depth 1 "$1" "$2"; }

# deploy SOURCE TARGET: copy a dotfile, keeping a different existing one.
deploy() {
  cmp -s "$1" "$2" && return
  if [ -e "$2" ]; then
    local backup
    backup="$2.bak-$(date +%Y%m%d-%H%M%S)"
    cp -p "$2" "$backup"
    echo "$2 differs, saved as $backup"
  fi
  cp "$1" "$2"
}

install_packages() {
  local sudo=()
  [ "$(id -u)" -eq 0 ] || sudo=(sudo)
  "${sudo[@]}" apt-get update
  "${sudo[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y \
    git zsh vim tmux wget curl ca-certificates unzip peco python3 python3-venv \
    make build-essential llvm libssl-dev zlib1g-dev libbz2-dev libreadline-dev \
    libsqlite3-dev libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev \
    libffi-dev liblzma-dev
}

install_python() {
  local version=${PYTHON_VERSION:-$(cat "$repo/.python-version")}
  export PYENV_ROOT="$HOME/.pyenv" PATH="$HOME/.pyenv/bin:$PATH"
  clone https://github.com/pyenv/pyenv.git "$PYENV_ROOT" &&
    MAKE_OPTS="${MAKE_OPTS:--j$(nproc)}" pyenv install --skip-existing "$version" &&
    pyenv global "$version" || return
  if [ -e ~/.python-version ]; then
    echo "~/.python-version ($(cat ~/.python-version)) still overrides pyenv's global $version"
  fi
  # zsh gets this from .zshrc.
  if ! grep -qs 'pyenv init' ~/.bashrc; then
    cat >>~/.bashrc <<'EOF'

export PYENV_ROOT="$HOME/.pyenv"
export PATH="$HOME/.local/bin:$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
EOF
  fi
}

install_dotfiles() {
  mkdir -p ~/.zsh ~/cli &&
    clone https://github.com/zsh-users/zsh-autosuggestions.git ~/.zsh/zsh-autosuggestions &&
    deploy "$repo/.git-prompt.sh" ~/.zsh/.git-prompt.sh &&
    deploy "$repo/cli/macro.sh" ~/cli/macro.sh &&
    deploy "$repo/.tmux.conf" ~/.tmux.conf &&
    deploy "$repo/.zshrc" ~/.zshrc
}

install_vim() {
  mkdir -p ~/.vim/autoload ~/.vim/colors &&
    curl -fsSL -o ~/.vim/autoload/plug.vim \
      https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim &&
    curl -fsSL -o ~/.vim/colors/molokai.vim \
      https://raw.githubusercontent.com/tomasr/molokai/master/colors/molokai.vim &&
    deploy "$repo/.vimrc" ~/.vimrc &&
    vim -es -u ~/.vimrc -i NONE -c 'PlugInstall --sync' -c qa </dev/null >/dev/null || true
  [ -d ~/.vim/plugged/nerdtree ]
}

install_ghq() {
  command -v ghq >/dev/null && return
  local arch base tmp
  case $(uname -m) in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) echo "No ghq build for $(uname -m)" >&2; return 1 ;;
  esac
  base=https://github.com/x-motemen/ghq/releases/latest/download
  tmp=$(mktemp -d)
  if curl -fsSL -o "$tmp/ghq_linux_$arch.zip" "$base/ghq_linux_$arch.zip" &&
    curl -fsSL -o "$tmp/SHASUMS" "$base/SHASUMS" &&
    (cd "$tmp" && grep "ghq_linux_$arch.zip" SHASUMS | sha1sum -c -) &&
    unzip -q "$tmp/ghq_linux_$arch.zip" -d "$tmp" &&
    mkdir -p ~/.local/bin &&
    install -m 755 "$tmp/ghq_linux_$arch/ghq" ~/.local/bin/ghq
  then
    rm -rf "$tmp"
  else
    rm -rf "$tmp"
    return 1
  fi
}

research_setup() {
  local script=$1_setup.py
  [ "$1" = claude ] && script=research_setup.py
  python3 "$repo/setup/$script" --apply
}

if [ $system = 1 ]; then
  step "System packages"
  install_packages # everything below needs these, so a failure stops here
  try "Python (pyenv)" install_python
  try "zsh and tmux" install_dotfiles
  try "vim" install_vim
  try "ghq" install_ghq
fi
for agent in "${agents[@]}"; do
  try "$agent" bash "$repo/install/$agent.sh"
done
[ $herdr = 1 ] && try "herdr" bash "$repo/install/herdr.sh"
if [ $research = 1 ]; then
  for agent in "${agents[@]}"; do
    try "$agent research setup" research_setup "$agent"
  done
fi

if [ ${#failed[@]} -gt 0 ]; then
  printf '\nFailed: %s\n' "$(IFS=';'; echo "${failed[*]}")" >&2
  exit 1
fi
printf '\nDone. Start a new shell with: exec zsh -l\n'
