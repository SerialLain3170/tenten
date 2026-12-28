#!/usr/bin/env python3
"""Codex CLI research setup for Linux. Python 3.9+. No flags = preview.

python3 codex_setup.py --list
python3 codex_setup.py --doctor
python3 codex_setup.py --apply
python3 codex_setup.py --profile connected --apply --with playwright,hooks
python3 codex_setup.py --only project --apply      # inside a Git repo
python3 codex_setup.py --remove-hooks --apply
Skills go to ~/.agents/skills (shared with Antigravity and OpenCode) and are
manual: call them as $lab-ideas. Export WANDB_API_KEY and
GITHUB_PERSONAL_ACCESS_TOKEN in the shell that starts codex; only the variable
names are written to config.toml. New hooks stay off until trusted in /hooks.
"""
import json
import os
from pathlib import Path
import re
import sys

import common

HOME = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser().resolve()
CONFIG = HOME/"config.toml"
HOOKS = HOME/"hooks.json"
HELPER = HOME/"hooks"/"research-setup.py"
BEGIN, END = "# >>> research-setup alerts >>>", "# <<< research-setup alerts <<<"
EVENTS = {"disk-check": ("SessionStart", "^(startup|resume)$"),
          "syntax-check": ("PostToolUse", "^apply_patch$")}


def config_text():
    old = common.read_file(CONFIG)
    return old, (old or b"").decode()


def has_table(text, *path):
    """Is this TOML table present, as a header or as a dotted key?"""
    name = r"\s*\.\s*".join(f"[\"']?{re.escape(p)}[\"']?" for p in path)
    return re.search(rf"(?m)^\s*(?:\[\s*{name}\s*[\].]|{name}\s*[.=])", text) is not None


def append(block, apply):
    old, text = config_text()
    text = text.rstrip("\n")+"\n\n" if text.strip() else ""
    common.replace_file(CONFIG, old, (text+block).encode(), apply)


def ours(hook):
    return isinstance(hook, dict) and str(HELPER) in str(hook.get("command"))


def drop_hooks(cfg):
    hooks = cfg.get("hooks", {})
    for event in list(hooks):
        kept = []
        for group in hooks[event]:
            rest = [h for h in group["hooks"] if not ours(h)]
            if rest or not group["hooks"]:
                kept.append(dict(group, hooks=rest))
        if kept:
            hooks[event] = kept
        else:
            del hooks[event]


class Codex(common.Agent):
    title, cli, installer = "Codex", "codex", "install/codex.sh"
    agents_dir = HOME/"agents"
    hooks = ("alerts", "done-bell", *EVENTS)
    next_steps = ("Restart codex. Trust new hooks in /hooks, check /mcp and /skills. "
                  "OAuth servers: codex mcp login NAME --no-browser")

    def agent_file(self, name, desc, body):
        # Codex agents inherit the parent's sandbox; a file cannot tighten it.
        body = "Stay read-only: never edit files or run commands that write.\n"+body
        lines = [f"{k} = {json.dumps(v)}" for k, v in
                 (("name", name), ("description", desc), ("developer_instructions", body))]
        return name+".toml", "\n".join(lines)+"\n"

    def has_mcp(self, name):
        return has_table(config_text()[1], "mcp_servers", name)

    def add_mcp(self, name, server, apply):
        # "codex mcp add" opens an OAuth browser flow and blocks on a headless host.
        lines = [f"[mcp_servers.{name}]"]
        if "url" in server:
            lines.append(f"url = {json.dumps(server['url'])}")
            if server["token"]:
                lines.append(f"bearer_token_env_var = {json.dumps(server['token'])}")
        else:
            lines += [f"command = {json.dumps(server['command'])}",
                      f"args = {json.dumps(server['args'])}"]
        append("\n".join(lines)+"\n", apply)

    def set_hooks(self, names, apply):
        kinds = [kind for hook, kind in (("alerts", "approval-requested"),
                                         ("done-bell", "agent-turn-complete")) if hook in names]
        if kinds:
            old, text = config_text()
            block = re.search(re.escape(BEGIN)+r".*?"+re.escape(END)+r"\n?", text, re.S)
            if block:  # keep what an earlier run enabled
                kinds = [k for k in ("approval-requested", "agent-turn-complete")
                         if k in kinds or k in block.group(0)]
                text = text[:block.start()]+text[block.end():]
            if has_table(text, "tui"):
                raise ValueError(f"[tui] already exists in {CONFIG}. Add there: notifications = "
                                 f"{json.dumps(kinds)}, notification_method = \"bel\"")
            text = text.rstrip("\n")+"\n\n" if text.strip() else ""
            text += (f"{BEGIN}\n[tui]\nnotifications = {json.dumps(kinds)}\n"
                     f'notification_method = "bel"\nnotification_condition = "always"\n{END}\n')
            common.replace_file(CONFIG, old, text.encode(), apply)
        events = [EVENTS[n] for n in names if n in EVENTS]
        if not events:
            return

        def change(cfg):
            hooks = cfg.setdefault("hooks", {})
            for event, matcher in events:
                groups = hooks.setdefault(event, [])
                if not any(ours(h) for g in groups for h in g["hooks"]):
                    groups.append({"matcher": matcher, "hooks": [{
                        "type": "command", "timeout": 5,
                        "command": common.helper_command(HELPER, "codex")}]})
        common.install_helper(HELPER, apply)
        common.edit_json(HOOKS, change, apply)

    def remove_hooks(self, apply):
        common.edit_json(HOOKS, drop_hooks, apply)
        old, text = config_text()
        new = re.sub(r"\n?"+re.escape(BEGIN)+r".*?"+re.escape(END)+r"\n?", "", text, flags=re.S)
        if new != text:
            common.replace_file(CONFIG, old, new.encode(), apply)


if __name__ == "__main__":
    sys.exit(Codex().main(__doc__))
