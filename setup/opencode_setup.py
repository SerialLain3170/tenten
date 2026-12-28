#!/usr/bin/env python3
"""OpenCode v2 research setup for Linux. Python 3.9+. No flags = preview.

python3 opencode_setup.py --list
python3 opencode_setup.py --doctor
python3 opencode_setup.py --apply
python3 opencode_setup.py --profile connected --apply --with playwright,hooks
python3 opencode_setup.py --only project --apply      # inside a Git repo
python3 opencode_setup.py --remove-hooks --apply
Skills go to ~/.agents/skills (shared with Codex and Antigravity) and are manual.
OpenCode also reads ~/.claude/skills, so Claude Code's skills appear as well.
Needs v2 (install/opencode.sh): v1, still "latest" on npm, has another config
format. Export WANDB_API_KEY and GITHUB_PERSONAL_ACCESS_TOKEN before starting
opencode; the config only holds {env:NAME} references.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys

import common

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser()/"opencode"
CLI_FILE = CONFIG/"cli.json"
HELPER = CONFIG/"research-setup.py"  # not in plugins/, which OpenCode scans
PLUGIN = CONFIG/"plugins"/"research-setup.js"

PLUGIN_CODE = r'''// Written by opencode_setup.py. Checks small .py/.json files after an edit.
import { spawnSync } from "node:child_process"

const [command, ...args] = __COMMAND__

export default {
  id: "research-setup",
  async setup(ctx) {
    await ctx.tool.hook("execute.after", (event) => {
      if (event.status !== "completed" || !["write", "edit", "patch"].includes(event.tool)) return
      const input = JSON.stringify({ cwd: ctx.location.directory, tool_input: event.input })
      const run = spawnSync(command, args, { input, encoding: "utf8", timeout: 5000 })
      let message
      try {
        message = JSON.parse(run.stdout).message
      } catch {}
      if (!message) return
      const { content, output } = event.result
      const parts = Array.isArray(content)
        ? content
        : [{ type: "text", text: content ?? (typeof output === "string" ? output : "Edited.") }]
      event.result = { ...event.result, content: [...parts, { type: "text", text: message }] }
    })
  },
}
'''


def config_file():
    """The global config: an existing .jsonc or .json, else a new .json."""
    found = [p for p in (CONFIG/"opencode.jsonc", CONFIG/"opencode.json") if p.exists()]
    return found[0] if found else CONFIG/"opencode.json"


class OpenCode(common.Agent):
    title, cli, installer = "OpenCode", "opencode", "install/opencode.sh"
    agents_dir = CONFIG/"agents"
    # One setting covers approvals, errors and finished turns. No disk-check:
    # plugins run in a background server without a session-start message.
    hooks = ("alerts", "syntax-check")
    hidden_by_agents_md = ("CLAUDE.md",)
    next_steps = ("Restart opencode (opencode service restart). Check /mcps. "
                  "OAuth servers: opencode mcp auth NAME")

    def agent_file(self, name, desc, body):
        rules = [("*", "deny"), ("read", "allow"), ("glob", "allow"), ("grep", "allow")]
        text = "".join(f'  - action: "{a}"\n    resource: "*"\n    effect: {e}\n' for a, e in rules)
        # The broad read rule would override the default protection of .env files.
        for pattern in ("*.env", "*.env.*"):
            text += f'  - action: read\n    resource: "{pattern}"\n    effect: deny\n'
        return name+".md", (f"---\ndescription: {desc}\nmode: subagent\npermissions:\n{text}---\n\n"
                            +body)

    def has_mcp(self, name):
        # A text match also works for JSONC. "opencode mcp add" would overwrite.
        return any(re.search(rf'"{re.escape(name)}"\s*:\s*\{{', p.read_text(encoding="utf-8"))
                   for p in (CONFIG/"opencode.jsonc", CONFIG/"opencode.json") if p.exists())

    def add_mcp(self, name, server, apply):
        self.need_v2(apply)
        if "command" in server:
            entry = {"type": "local", "command": [server["command"], *server["args"]]}
        else:
            entry = {"type": "remote", "url": server["url"]}
            if server["token"]:
                entry["oauth"] = False
                entry["headers"] = {"Authorization": "Bearer {env:"+server["token"]+"}"}
        path = config_file()
        try:
            common.edit_json(path, lambda cfg: cfg.setdefault("mcp", {}).setdefault("servers", {})
                             .update({name: entry}), apply)
        except ValueError as exc:
            raise ValueError(f"{exc}\nAdd under mcp.servers: {json.dumps({name: entry})}") from None

    def need_v2(self, apply):
        if apply:
            version = sp.check_output(["opencode", "--version"], text=True, timeout=30).strip()
            if not re.search(r"\bv?([2-9]|\d\d+)\.\d+\.\d+", version):
                raise ValueError(f"OpenCode v2 needed, found {version}. See install/opencode.sh")

    def set_hooks(self, names, apply):
        if apply and not shutil.which("opencode"):
            raise ValueError("opencode is not on PATH. Run install/opencode.sh first.")
        self.need_v2(apply)
        if "alerts" in names:
            common.edit_json(CLI_FILE, lambda cfg: cfg.setdefault("attention", {})
                             .update(notifications=True), apply)
        if "syntax-check" in names:
            common.install_helper(HELPER, apply)
            command = [sys.executable, "-I", "-S", str(HELPER), "opencode"]
            code = PLUGIN_CODE.replace("__COMMAND__", json.dumps(command))
            common.replace_file(PLUGIN, common.read_file(PLUGIN), code.encode(), apply)

    def remove_hooks(self, apply):
        if PLUGIN.is_file():
            print("- remove", PLUGIN)
            if apply:
                PLUGIN.unlink()
        print("Notifications are left as is; change attention.notifications in", CLI_FILE)


if __name__ == "__main__":
    sys.exit(OpenCode().main(__doc__))
