"""Command-line interface; JSON output by default, text packs by request."""
import argparse
import json
import sqlite3
import sys

from . import Engine, ForgeError, __version__, compress_output
from .native import Backend, NativeError
from .integrations import agent_config


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="contextforge")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--root", default=".", help="Git repository directory")
    p.add_argument("--native", help="Absolute path to Blood kernel executable")
    p.add_argument("--native-library", help="Path to Blood kernel shared library")
    cmds = p.add_subparsers(dest="command", required=True)
    ix = cmds.add_parser("index", help="Build/update repository index")
    ix.add_argument("path", nargs="?")
    search = cmds.add_parser("search", help="Search indexed paths, symbols and content")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=20)
    cmds.add_parser("map", help="List indexed paths, symbols and import declarations")
    cmds.add_parser("graph", help="Resolve conservative local dependency graph")
    dup = cmds.add_parser("duplicates", help="Report exact and near duplicates")
    dup.add_argument("--threshold", type=float, default=0.8)
    dup.add_argument("--max-files", type=int, default=500)
    watch = cmds.add_parser("watch", help="Refresh incrementally while the repository changes")
    watch.add_argument("--interval", type=float, default=2, help="Polling/reconciliation interval")
    watch.add_argument("--watcher", help="Absolute path to Blood native watcher")
    watch.add_argument("--iterations", type=int, default=0, help="0 runs until interrupted")
    config = cmds.add_parser("agent-config", help="Print reviewable local MCP configuration")
    config.add_argument("--target", required=True)
    cmds.add_parser("backend", help="Report configured kernel")
    for command in ("pack", "handoff"):
        sub = cmds.add_parser(command)
        sub.add_argument("--query", default="")
        sub.add_argument("--budget", type=int, default=12000, help="UTF-8 byte proxy or exact encoding tokens")
        sub.add_argument("--encoding", help="Explicit tiktoken encoding for exact text count")
        sub.add_argument("--reserve", type=int, default=0)
        sub.add_argument("--depth", type=int, default=1, help="Dependency expansion depth")
        sub.add_argument("--text", action="store_true")
        if command == "handoff":
            sub.add_argument("--target", required=True)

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
            serve(args.root, backend=Backend(args.native, args.native_library))
            return 0
        else:
            backend = Backend(args.native, args.native_library)
            if args.command == "backend":
                print(json.dumps({"backend": backend.name}))
                return 0
            engine = Engine(getattr(args, "path", None) or args.root, backend=backend)
            if args.command == "watch":
                for event in engine.watch(args.interval, args.iterations, args.watcher):
                    print(json.dumps(event), flush=True)
                return 0
            options = dict(encoding=getattr(args, "encoding", None),
                           reserve=getattr(args, "reserve", 0), dependency_depth=getattr(args, "depth", 1))
            result = {
                "index": lambda: engine.index(),
                "search": lambda: engine.search(args.query, args.limit),
                "map": lambda: engine.repository_map(),
                "graph": lambda: engine.graph(),
                "duplicates": lambda: engine.duplicates(args.threshold, args.max_files),
                "agent-config": lambda: agent_config(args.target, engine.root, native=backend.executable, library=backend.library),
                "pack": lambda: engine.pack(args.query, args.budget, **options),
                "changes": lambda: engine.changes(args.since),
                "handoff": lambda: engine.handoff(args.target, args.query, args.budget, **options),
            }[args.command]()
        if getattr(args, "text", False):
            sys.stdout.write(result["context"]["text"] if args.command == "handoff" else result["text"])
        else:
            print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except KeyboardInterrupt:
        return 130
    except (ForgeError, NativeError, OSError, sqlite3.Error, ValueError) as exc:
        print(f"contextforge: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
