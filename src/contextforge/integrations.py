"""Reviewable agent configuration; never writes agent configuration or starts agents."""
import json
import os
import sys
from pathlib import Path


def agent_config(target, root, executable=None, native=None, library=None):
    # Keep the virtualenv launcher path; resolving a symlink can select the
    # base interpreter without the installed package or SDK.
    exe = os.path.abspath(os.path.expanduser(executable or sys.executable))
    args = ["-m", "contextforge", "--root", str(Path(root).resolve())]
    if native and library:
        raise ValueError("Choose one native backend.")
    if native:
        args.extend(["--native", str(Path(native).expanduser().resolve())])
    if library:
        args.extend(["--native-library", str(Path(library).expanduser().resolve())])
    args.append("mcp")
    entry = {"command": exe, "args": args}
    if target == "opencode":
        return {"format": "json", "filename": "opencode.jsonc",
                "config": {"mcp": {"servers": {"contextforge": {"type": "local", "command": [exe, *args]}}}}}
    if target == "opencode-v1":
        return {"format": "json", "filename": "opencode.json",
                "config": {"mcp": {"contextforge": {"type": "local", "command": [exe, *args]}}}}
    if target == "codex":
        # JSON string escaping is valid TOML basic string escaping for normal paths.
        return {"format": "toml", "filename": "config.toml",
                "config": "[mcp_servers.contextforge]\ncommand = " + json.dumps(exe, ensure_ascii=False) +
                          "\nargs = " + json.dumps(args, ensure_ascii=False) + "\n"}
    if target == "hermes":
        return {"format": "yaml-compatible-json", "filename": "config.yaml",
                "config": {"mcp_servers": {"contextforge": entry}}}
    if target in {"claude-code", "generic"}:
        return {"format": "json", "filename": ".mcp.json",
                "config": {"mcpServers": {"contextforge": entry}}}
    raise ValueError("Unsupported MCP config target; use a portable handoff instead.")
