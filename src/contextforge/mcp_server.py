"""Optional official MCP SDK; local stdio only, fixed repository root."""
import argparse
from .engine import Engine, ForgeError


def create_server(root=".", backend=None):
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ForgeError("Install optional MCP support: pip install '.[mcp]'") from exc
    engine = Engine(root, backend=backend)
    server = FastMCP("BloodContextForge")

    @server.tool()
    def index() -> dict:
        """Refresh local source index. No source modifications."""
        return engine.index()

    @server.tool()
    def search(query: str, limit: int = 20) -> list[dict]:
        """Find likely relevant indexed source, with provenance."""
        return engine.search(query, limit)

    @server.tool()
    def repository_map() -> list[dict]:
        """Return declared symbols and import strings; not a resolved graph."""
        return engine.repository_map()

    @server.tool()
    def graph() -> dict:
        """Conservative local dependency edges and unresolved imports."""
        return engine.graph()

    @server.tool()
    def duplicates(threshold: float = 0.8, max_files: int = 500) -> dict:
        """Report exact and potential near-duplicate files."""
        return engine.duplicates(threshold, max_files)

    @server.tool()
    def pack(query: str = "", budget: int = 12000, encoding: str | None = None,
             reserve: int = 0, dependency_depth: int = 1) -> dict:
        """Prepare bounded context using byte proxy or an explicit tokenizer encoding."""
        return engine.pack(query, budget, encoding=encoding, reserve=reserve, dependency_depth=dependency_depth)

    @server.tool()
    def changes(since: str) -> dict:
        """Report changed paths and refresh the index."""
        return engine.changes(since)

    @server.tool()
    def handoff(target: str, query: str = "", budget: int = 12000, encoding: str | None = None, reserve: int = 0) -> dict:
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
