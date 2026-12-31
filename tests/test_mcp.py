"""Real subprocess MCP tests, including cross-major clients via an optional env var."""
import asyncio
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import asynccontextmanager
from datetime import timedelta
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from unittest.mock import patch

from contextforge import ForgeError
from contextforge.mcp_server import _server_class

TOOLS = {
    "index": set(), "search": {"query", "limit"}, "repository_map": set(),
    "graph": set(), "duplicates": {"threshold", "max_files"},
    "pack": {"query", "budget", "encoding", "reserve", "dependency_depth"},
    "changes": {"since"}, "handoff": {"target", "query", "budget", "encoding", "reserve"},
}
LIST_TOOLS = {"search", "repository_map"}
SOURCE = str(Path(__file__).resolve().parents[1] / "src")
HAS_MCP = importlib.util.find_spec("mcp") is not None
MAJOR = version("mcp").split(".")[0] if HAS_MCP else None


class AdapterTests(unittest.TestCase):
    def test_missing_sdk(self):
        with patch("contextforge.mcp_server.version", side_effect=PackageNotFoundError):
            with self.assertRaisesRegex(ForgeError, "Install optional MCP support"):
                _server_class()

    def test_unsupported_major(self):
        with patch("contextforge.mcp_server.version", return_value="3.0.0"):
            with self.assertRaisesRegex(ForgeError, "Unsupported MCP SDK"):
                _server_class()


@unittest.skipUnless(HAS_MCP, "optional MCP SDK not installed")
class MCPTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="contextforge mcp ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "authorized"
        self.other = Path(temp.name).resolve() / "outside"
        for root in (self.root, self.other):
            root.mkdir()
            self.git(root, "init", "-q")
        self.auth = "import helpers\ndef authenticate(): return helpers.session('東京 café 🤖')\n"
        self.write(self.root, "auth.py", self.auth)
        self.write(self.root, "helpers.py", "def session(user): return user\n")
        self.write(self.root, "copy.py", self.auth)
        self.write(self.root, "AGENTS.md", "Preserve important constraints.\n")
        self.write(self.root, ".gitignore", "ignored.py\n")
        self.write(self.other, "outside.py", "def outside_only_sentinel(): pass\n")
        for root in (self.root, self.other):
            self.git(root, "add", ".")
            self.git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "commit", "-qm", "initial")
        self.write(self.root, "new.py", "def changed(): return 42\n")
        self.write(self.root, "ignored.py", "outside_only_sentinel\n")
        self.write(self.root, ".env", "outside_only_sentinel\n")
        (self.root / "escape.py").symlink_to(self.other / "outside.py")

    @staticmethod
    def git(root, *args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE)

    @staticmethod
    def write(root, name, text):
        (root / name).write_text(text, encoding="utf-8")

    def params(self, root=None, command=None, env=None):
        from mcp import StdioServerParameters
        root = root or self.root
        executable = os.environ.get("CONTEXTFORGE_MCP_TEST_SERVER_PYTHON", sys.executable)
        argv = command or [executable, "-m", "contextforge", "--root", str(root), "mcp"]
        # Explicit source path for source-only runs; no configured native backend.
        child_env = {"PYTHONPATH": SOURCE, "CONTEXTFORGE_NATIVE": "",
                     "CONTEXTFORGE_NATIVE_LIBRARY": ""}
        for key in ("TIKTOKEN_CACHE_DIR", "REQUESTS_CA_BUNDLE", "HTTPS_PROXY", "NO_PROXY"):
            if key in os.environ:
                child_env[key] = os.environ[key]
        child_env.update(env or {})
        return StdioServerParameters(command=argv[0], args=argv[1:], env=child_env)

    @asynccontextmanager
    async def session(self, params):
        from mcp import ClientSession
        from mcp.client.stdio import stdio_client
        timeout = timedelta(seconds=20) if MAJOR == "1" else 20.0
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=timeout) as session:
                initialized = (await session.initialize()).model_dump(by_alias=True)
                self.assertEqual(initialized["serverInfo"]["name"], "BloodContextForge")
                await self.discovery(session)
                yield session

    async def discovery(self, session):
        tools = {t.name: t.model_dump(by_alias=True) for t in (await session.list_tools()).tools}
        self.assertEqual(set(tools), set(TOOLS))
        for name, params in TOOLS.items():
            with self.subTest(tool=name):
                schema = tools[name]["inputSchema"]
                self.assertEqual(set(schema.get("properties", {})), params)
                self.assertEqual(tools[name]["outputSchema"]["type"], "object")
                if name in LIST_TOOLS:
                    self.assertIn("result", tools[name]["outputSchema"]["properties"])
        self.assertEqual(tools["search"]["inputSchema"]["required"], ["query"])
        self.assertEqual(tools["changes"]["inputSchema"]["required"], ["since"])
        self.assertEqual(tools["handoff"]["inputSchema"]["required"], ["target"])

    async def result(self, session, name, args=None):
        wire = (await session.call_tool(name, args or {})).model_dump(by_alias=True)
        self.assertFalse(wire.get("isError"), wire)
        structured = wire.get("structuredContent")
        self.assertIsInstance(structured, dict, wire)
        blocks = wire["content"]
        self.assertTrue(all(block["type"] == "text" for block in blocks))
        if name in LIST_TOOLS:
            payload = structured["result"]
            self.assertIsInstance(payload, list)
            # SDKs render lists either as individual JSON objects or (notably
            # for an empty list on newer 2.x) a single JSON array.
            decoded = [json.loads(b["text"]) for b in blocks]
            if len(decoded) == 1 and isinstance(decoded[0], list):
                decoded = decoded[0]
            self.assertEqual(decoded, payload)
        else:
            self.assertEqual(len(blocks), 1)
            self.assertEqual(json.loads(blocks[0]["text"]), structured)
            payload = structured
        return payload

    async def error(self, session, name, args, expected=None):
        # Protocol/validation errors can be RPC errors in v2; domain errors
        # must be visible as failures, not successful result data.
        from mcp.shared import exceptions
        cls = exceptions.McpError if MAJOR == "1" else exceptions.MCPError
        try:
            wire = (await session.call_tool(name, args)).model_dump(by_alias=True)
        except cls as exc:
            message = str(exc)
        else:
            self.assertTrue(wire.get("isError"), wire)
            self.assertIsNone(wire.get("structuredContent"))
            message = " ".join(b.get("text", "") for b in wire["content"])
        if expected:
            self.assertIn(expected.lower(), message.lower())

    async def all_tools(self, session):
        stats = await self.result(session, "index")
        self.assertEqual(stats["indexed"], 6)
        self.assertEqual(stats["revision"], self.git(self.root, "rev-parse", "HEAD").decode().strip())
        found = await self.result(session, "search", {"query": "authenticate"})
        self.assertEqual({row["path"] for row in found}, {"auth.py", "copy.py"})
        self.assertEqual(await self.result(session, "search", {"query": "no_such_word"}), [])
        self.assertEqual(found[0]["sha256"], hashlib.sha256(self.auth.encode()).hexdigest())
        mapped = await self.result(session, "repository_map")
        self.assertIn("helpers.py", {row["path"] for row in mapped})
        graph = await self.result(session, "graph")
        self.assertIn(("auth.py", "helpers.py"), {(e["source"], e["target"]) for e in graph["edges"]})
        dup = await self.result(session, "duplicates", {"threshold": 0.8, "max_files": 20})
        self.assertIn({"auth.py", "copy.py"}, [set(group) for group in dup["exact"]])
        pack = await self.result(session, "pack", {"query": "authenticate", "budget": 1500})
        self.assertIn("auth.py", pack["included"])
        self.assertIn("AGENTS.md", pack["included"])
        self.assertNotIn("copy.py", pack["included"])
        changes = await self.result(session, "changes", {"since": "HEAD"})
        self.assertIn("new.py", changes["paths"])
        self.assertNotIn(".env", changes["paths"])
        for target in ("opencode", "hermes"):
            handoff = await self.result(session, "handoff", {"target": target, "query": "authenticate",
                                                              "budget": 1500})
            self.assertEqual(handoff["target"], target)
            self.assertEqual(handoff["schema_version"], 1)
            self.assertEqual(handoff["context"]["text"], pack["text"])

    def run_async(self, coro):
        asyncio.run(asyncio.wait_for(coro, 90))

    def test_stdio_all_eight_tools(self):
        async def check():
            async with self.session(self.params()) as session:
                await self.all_tools(session)
        self.run_async(check())

    def test_stdio_errors_and_recovery(self):
        async def check():
            async with self.session(self.params()) as session:
                await self.error(session, "search", {"query": "authenticate"}, "no index")
                await self.result(session, "index")
                cases = [
                    ("search", {"query": "auth", "limit": 0}, "limit"),
                    ("search", {}, None),
                    ("search", {"query": "auth", "limit": "nonsense"}, None),
                    ("pack", {"budget": 255}, "budget"),
                    ("pack", {"budget": 800, "reserve": 800}, "budget"),
                    ("pack", {"dependency_depth": 5}, "depth"),
                    ("pack", {"encoding": "not-a-real-encoding"}, "encoding"),
                    ("duplicates", {"threshold": 0.1}, "threshold"),
                    ("duplicates", {"max_files": 0}, "limit"),
                    ("changes", {"since": "--help"}, "revision"),
                    ("changes", {"since": "missing-revision"}, "revision"),
                    ("handoff", {"target": "not-supported"}, "target"),
                    ("unknown_tool", {}, None),
                ]
                for name, args, expected in cases:
                    with self.subTest(tool=name, args=args):
                        await self.error(session, name, args, expected)
                self.assertTrue(await self.result(session, "search", {"query": "authenticate"}))
        self.run_async(check())

    def test_stdio_repository_isolation(self):
        async def check():
            # Inherited Git worktree overrides must not redirect the fixed root.
            override = {"GIT_DIR": str(self.other / ".git"), "GIT_WORK_TREE": str(self.other)}
            async with self.session(self.params(env=override)) as a:
                await self.result(a, "index")
                self.assertEqual(await self.result(a, "search", {"query": "outside_only_sentinel"}), [])
                paths = {row["path"] for row in await self.result(a, "repository_map")}
                self.assertFalse(paths & {"outside.py", "escape.py", ".env", "ignored.py"})
                # Unrecognised root args may be rejected or ignored, never honoured.
                from mcp.shared import exceptions
                cls = exceptions.McpError if MAJOR == "1" else exceptions.MCPError
                try:
                    attempt = (await a.call_tool("index", {"root": str(self.other)})).model_dump(by_alias=True)
                except cls:
                    pass
                else:
                    if not attempt.get("isError"):
                        self.assertEqual(attempt["structuredContent"]["indexed"], 6)
                self.assertFalse((self.other / ".contextforge").exists())
                async with self.session(self.params(root=self.other)) as b:
                    await self.result(b, "index")
                    self.assertEqual(await self.result(b, "search", {"query": "authenticate"}), [])
                    self.assertEqual((await self.result(b, "search", {"query": "outside_only_sentinel"}))[0]["path"],
                                     "outside.py")
                self.assertEqual(await self.result(a, "search", {"query": "outside_only_sentinel"}), [])
                pack = await self.result(a, "pack", {"query": "", "budget": 5000})
                self.assertNotIn("outside_only_sentinel", pack["text"])
        self.run_async(check())

    def assert_budget(self, pack, encoding=None):
        if encoding:
            import tiktoken
            used = len(tiktoken.get_encoding(encoding).encode_ordinary(pack["text"]))
            self.assertEqual(pack["budget_unit"], "tokens")
        else:
            used = len(pack["text"].encode("utf-8"))
            self.assertEqual(pack["budget_unit"], "utf8_bytes_proxy")
        self.assertEqual(pack["used"], used)
        self.assertLessEqual(used + pack["reserve"], pack["budget"])

    def test_stdio_byte_budget_and_concurrency(self):
        async def check():
            async with self.session(self.params()) as session:
                for budget in (700, 1500, 2400):
                    args = {"query": "authenticate", "budget": budget, "reserve": 100}
                    pack, handoff, _ = await asyncio.gather(
                        self.result(session, "pack", args),
                        self.result(session, "handoff", dict(args, target="hermes")),
                        self.result(session, "index"))
                    self.assert_budget(pack)
                    self.assert_budget(handoff["context"])
                    self.assertIn("AGENTS.md", pack["included"])
                self.write(self.root, "AGENTS.md", "Mandatory instruction " * 300)
                await self.error(session, "pack", {"budget": 500}, "instructions")
        self.run_async(check())

    @unittest.skipUnless(importlib.util.find_spec("tiktoken"), "optional tokenizer not installed")
    def test_stdio_exact_token_budget(self):
        async def check():
            async with self.session(self.params()) as session:
                args = {"query": "authenticate", "budget": 300, "reserve": 50,
                        "encoding": "cl100k_base"}
                pack = await self.result(session, "pack", args)
                self.assert_budget(pack, args["encoding"])
                self.assertIn("auth.py", pack["included"])
                handoff = await self.result(session, "handoff", dict(args, target="opencode"))
                self.assert_budget(handoff["context"], args["encoding"])
        self.run_async(check())

    def test_generated_config_commands(self):
        async def check():
            for target in ("hermes", "opencode", "opencode-v1"):
                with self.subTest(target=target):
                    env = dict(os.environ, PYTHONPATH=SOURCE, CONTEXTFORGE_NATIVE="",
                               CONTEXTFORGE_NATIVE_LIBRARY="")
                    command = [sys.executable, "-m", "contextforge", "--root", str(self.root),
                               "agent-config", "--target", target]
                    fragment = json.loads(subprocess.check_output(command, env=env))
                    config = fragment["config"]
                    if target == "hermes":
                        entry = config["mcp_servers"]["contextforge"]
                        argv = [entry["command"], *entry["args"]]
                    else:
                        entry = config["mcp"]["servers" if target == "opencode" else "contextforge"]
                        if target == "opencode":
                            entry = entry["contextforge"]
                        self.assertEqual(entry["type"], "local")
                        argv = entry["command"]
                    self.assertEqual(argv[0], os.path.abspath(sys.executable))
                    self.assertEqual(argv[1:], ["-m", "contextforge", "--root", str(self.root), "mcp"])
                    # If installed, use the generated fragment with no source override.
                    # Source-only developer tests still exercise the exact command.
                    child_env = {"PYTHONPATH": ""} if self.is_installed() else {}
                    async with self.session(self.params(command=argv, env=child_env)) as session:
                        self.assertEqual((await self.result(session, "index"))["indexed"], 6)
            self.assertFalse((self.root / "config.yaml").exists())
            self.assertFalse((self.root / "opencode.jsonc").exists())
            self.assertFalse((self.root / "opencode.json").exists())
        self.run_async(check())

    def is_installed(self):
        # A source checkout may contain generated .egg-info discoverable on
        # PYTHONPATH even when the interpreter cannot import the installed app.
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        return subprocess.run([sys.executable, "-c", "import contextforge"],
                              cwd=self.other, env=env, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0

    @unittest.skipUnless(MAJOR == "2", "modern client API requires MCP 2")
    def test_modern_client_stdio(self):
        from mcp import Client
        from mcp.client.stdio import stdio_client
        async def check():
            async with Client(stdio_client(self.params()), mode="2026-07-28", read_timeout_seconds=20.0) as client:
                await self.discovery(client)
                await self.all_tools(client)
        self.run_async(check())


if __name__ == "__main__":
    unittest.main()
