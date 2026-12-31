"""Optional official MCP SDK; local stdio only, fixed repository root."""
import argparse
from functools import wraps
from importlib.metadata import PackageNotFoundError, version
from threading import Lock
from typing import Any

from .engine import Engine, ForgeError


def _server_class():
    """Select the official high-level server API; never fall back on a broken SDK."""
    try:
        installed = version("mcp")
    except PackageNotFoundError as exc:
        raise ForgeError("Install optional MCP support: pip install '.[mcp]'") from exc
    major = installed.split(".", 1)[0]
    try:
        if major == "1":
            from mcp.server.fastmcp import FastMCP
            from mcp.server.fastmcp.exceptions import ToolError
            return FastMCP, ToolError
        if major == "2":
            from mcp.server.mcpserver import MCPServer
            from mcp.server.mcpserver.exceptions import ToolError
            return MCPServer, ToolError
    except ImportError as exc:
        raise ForgeError(
            f"MCP SDK {installed} could not be imported; check its dependencies "
            "in an isolated Python environment."
        ) from exc
    raise ForgeError(f"Unsupported MCP SDK {installed}; install MCP 1.x or 2.x.")


def create_server(root=".", backend=None):
    server_cls, tool_error = _server_class()
    engine = Engine(root, backend=backend)
    server = server_cls("BloodContextForge")
    # MCP 2 executes synchronous handlers in worker threads. Serialise the
    # shared engine's multi-step index/read operations within this server.
    lock = Lock()

    def tool(fn):
        @wraps(fn)
        def invoke(*args, **kwargs):
            with lock:
                try:
                    return fn(*args, **kwargs)
                except (ForgeError, ValueError) as exc:
                    # Expected domain failures remain actionable in MCP 2,
                    # which otherwise hides unexpected exception messages.
                    raise tool_error(str(exc)) from exc
        return server.tool(structured_output=True)(invoke)

    @tool
    def index() -> dict[str, Any]:
        """Refresh local source index. No source modifications."""
        return engine.index()

    @tool
    def search(query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Find likely relevant indexed source, with provenance."""
        return engine.search(query, limit)

    @tool
    def repository_map() -> list[dict[str, Any]]:
        """Return declared symbols and import strings; not a resolved graph."""
        return engine.repository_map()

    @tool
    def graph() -> dict[str, Any]:
        """Conservative local dependency edges and unresolved imports."""
        return engine.graph()

    @tool
    def duplicates(threshold: float = 0.8, max_files: int = 500) -> dict[str, Any]:
        """Report exact and potential near-duplicate files."""
        return engine.duplicates(threshold, max_files)

    @tool
    def pack(query: str = "", budget: int = 12000, encoding: str | None = None,
             reserve: int = 0, dependency_depth: int = 1) -> dict[str, Any]:
        """Prepare bounded context using byte proxy or an explicit tokenizer encoding."""
        return engine.pack(query, budget, encoding=encoding, reserve=reserve, dependency_depth=dependency_depth)

    @tool
    def changes(since: str) -> dict[str, Any]:
        """Report changed paths and refresh the index."""
        return engine.changes(since)

    @tool
    def handoff(target: str, query: str = "", budget: int = 12000, encoding: str | None = None, reserve: int = 0) -> dict[str, Any]:
        """Export context data for a target agent; does not launch it."""
        return engine.handoff(target, query, budget, encoding=encoding, reserve=reserve)
    return server


def serve(root=".", backend=None):
    create_server(root, backend=backend).run(transport="stdio")


def main():
    parser = argparse.ArgumentParser(prog="contextforge-mcp")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    try:
        serve(args.root)
    except ForgeError as exc:
        parser.exit(1, f"contextforge-mcp: {exc}\n")
