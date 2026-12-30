"""Command-line interface; JSON output by default, text packs by request."""
import argparse
import json
import sqlite3
import sys

from . import Engine, ForgeError, __version__, compress_output


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="contextforge")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--root", default=".", help="Git repository directory")
    cmds = p.add_subparsers(dest="command", required=True)
    ix = cmds.add_parser("index", help="Build/update repository index")
    ix.add_argument("path", nargs="?")
    search = cmds.add_parser("search", help="Search indexed paths, symbols and content")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=20)
    cmds.add_parser("map", help="List indexed paths, symbols and import declarations")
    for command in ("pack", "handoff"):
        sub = cmds.add_parser(command)
        sub.add_argument("--query", default="")
        sub.add_argument("--budget", type=int, default=12000, help="UTF-8 byte proxy")
        if command == "handoff":
            sub.add_argument("--target", required=True)
        else:
            sub.add_argument("--text", action="store_true")
    changes = cmds.add_parser("changes")
    changes.add_argument("--since", required=True)
    cmds.add_parser("compress", help="Reduce repeated stdin lines without discarding errors")
    cmds.add_parser("mcp", help="Start optional stdio MCP server")
    return p


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "compress":
            result = compress_output(sys.stdin.read())
        elif args.command == "mcp":
            from .mcp_server import serve
            serve(args.root)
            return 0
        else:
            engine = Engine(getattr(args, "path", None) or args.root)
            result = {
                "index": lambda: engine.index(),
                "search": lambda: engine.search(args.query, args.limit),
                "map": lambda: engine.repository_map(),
                "pack": lambda: engine.pack(args.query, args.budget),
                "changes": lambda: engine.changes(args.since),
                "handoff": lambda: engine.handoff(args.target, args.query, args.budget),
            }[args.command]()
        if getattr(args, "text", False):
            sys.stdout.write(result["text"])
        else:
            print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except (ForgeError, OSError, sqlite3.Error, ValueError) as exc:
        print(f"contextforge: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
