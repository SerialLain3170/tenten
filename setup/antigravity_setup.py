#!/usr/bin/env python3
"""Antigravity CLI (agy) research setup for Linux. Python 3.9+. No flags = preview.

python3 antigravity_setup.py --list
python3 antigravity_setup.py --doctor
python3 antigravity_setup.py --apply
python3 antigravity_setup.py --profile connected --apply --with playwright,hooks
python3 antigravity_setup.py --only project --apply      # inside a Git repo
python3 antigravity_setup.py --remove-hooks --apply
Skills go to ~/.agents/skills (shared with Codex and OpenCode): /lab-ideas.
Antigravity has no manual-only switch, so it may also pick a skill by itself.
wandb and github go through "npx mcp-remote" (Node 20+), which reads
WANDB_API_KEY and GITHUB_PERSONAL_ACCESS_TOKEN from the environment. A direct
entry would need the key itself in mcp_config.json.
"""
from pathlib import Path
import shutil
import sys

import common

CONFIG = Path.home()/".gemini"/"config"
MCP_FILE = CONFIG/"mcp_config.json"
HOOKS = CONFIG/"hooks.json"
HELPER = CONFIG/"hooks"/"research-setup.py"
SETTINGS = Path.home()/".gemini"/"antigravity-cli"/"settings.json"
KEY = "research-setup"


class Antigravity(common.Agent):
    title, cli, installer = "Antigravity CLI", "agy", "install/antigravity.sh"
    agents_dir = CONFIG/"agents"
    # One setting covers approvals and finished turns, so there is no separate done-bell.
    hooks = ("alerts", "disk-check", "syntax-check")
    next_steps = "Restart agy. Check /hooks, /mcp (OAuth: Authenticate), /skills and /agents."

    def agent_file(self, name, desc, body):
        # Only documented tool names: an unknown one can hang the subagent.
        return name+".md", (
            f"---\nname: {name}\ndescription: {desc}\ntools:\n  - read_file\n  - run_command\n"
            "  - send_message\nmainAgent: false\ncommandExecutionPolicy: sandbox\n---\n\n"
            "Stay read-only: use commands only to list and search files.\n"+body)

    def has_mcp(self, name):
        return name in common.load_json(MCP_FILE)[1].get("mcpServers", {})

    def add_mcp(self, name, server, apply):
        if "command" in server:
            entry = server
        elif server["token"]:
            if apply and not shutil.which("npx"):
                raise ValueError("needs npx (Node 20+) on PATH to keep the token out of the config")
            # mcp-remote expands ${VAR} itself, so the key is not in argv either.
            entry = {"command": "npx", "args": [
                "-y", "mcp-remote@latest", server["url"],
                "--header", "Authorization:Bearer ${"+server["token"]+"}"]}
        else:
            entry = {"serverUrl": server["url"]}
        common.edit_json(MCP_FILE, lambda cfg: cfg.setdefault("mcpServers", {}).update({name: entry}),
                         apply)

    def set_hooks(self, names, apply):
        if "alerts" in names:
            common.edit_json(SETTINGS, lambda cfg: cfg.update(notifications=True), apply)
        handler = {"type": "command", "timeout": 5,
                   "command": common.helper_command(HELPER, "antigravity")}
        events = {}
        if "disk-check" in names:
            events["SessionStart"] = [handler]
        if "syntax-check" in names:
            events["PostToolUse"] = [{"matcher": "write_file|edit_file", "hooks": [handler]}]
        if events:
            common.install_helper(HELPER, apply)
            common.edit_json(HOOKS, lambda cfg: cfg.setdefault(KEY, {}).update(events), apply)

    def remove_hooks(self, apply):
        common.edit_json(HOOKS, lambda cfg: cfg.pop(KEY, None), apply)
        print('The "notifications" setting is left as is; change it in /settings.')


if __name__ == "__main__":
    sys.exit(Antigravity().main(__doc__))
