# tenten
Dotfiles, CLI scripts and coding-agent setup for remote Linux servers (Ubuntu/Debian).

```sh
git clone https://github.com/SerialLain3170/tenten.git && cd tenten
./build.sh                        # everything below
./build.sh --agents codex,claude  # only these agents
./build.sh --agents-only          # no apt, Python or dotfiles; needs no sudo
./build.sh --research             # also apply the research setup to each agent
```

`build.sh` can be run again. A dotfile that differs is saved as `*.bak-DATE` before it is replaced.

## Agents

| Agent | Install | Research setup |
| --- | --- | --- |
| Claude Code | `install/claude.sh` | `setup/research_setup.py` |
| Codex | `install/codex.sh` | `setup/codex_setup.py` |
| Antigravity (`agy`) | `install/antigravity.sh` | `setup/antigravity_setup.py` |
| OpenCode v2 | `install/opencode.sh` | `setup/opencode_setup.py` |
| herdr | `install/herdr.sh` | - |

Run `install/herdr.sh` again after adding an agent, so herdr can hook into it.

The setup scripts only print a preview until you add `--apply`:

```sh
python3 setup/codex_setup.py --list
python3 setup/codex_setup.py --profile connected --with hooks --apply
python3 setup/codex_setup.py --doctor
```

What differs between them:

| | Claude Code | Codex | Antigravity | OpenCode |
| --- | --- | --- | --- | --- |
| Skills | `~/.claude/skills` | `~/.agents/skills` | same | same, plus Claude's |
| Skills run only when called | yes | yes | no such switch | yes |
| Reviewer subagents read-only | enforced | by instruction | by instruction | enforced |
| `project` writes | `CLAUDE.local.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md` |
| `disk-check` hook | yes | yes | yes | no |
| Slack, Claude plugins | yes | no | no | no |

The last three share `setup/common.py`, which takes skill texts and sources from
`research_setup.py`. Edit them there.
