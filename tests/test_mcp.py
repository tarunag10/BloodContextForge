import asyncio
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK not installed")
class MCPTests(unittest.TestCase):
    def test_stdio_roundtrip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from datetime import timedelta

        async def check(root):
            source = str(Path(__file__).resolve().parents[1] / "src")
            env = dict(os.environ, PYTHONPATH=source)
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "contextforge", "--root", str(root), "mcp"],
                env=env,
            )
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=15)) as session:
                    await session.initialize()
                    names = {tool.name for tool in (await session.list_tools()).tools}
                    self.assertEqual(names, {"index", "search", "repository_map", "pack", "changes", "handoff", "graph", "duplicates"})
                    for name, args in [("index", {}), ("search", {"query": "authenticate"}),
                                       ("pack", {"query": "authenticate", "budget": 1000}),
                                       ("handoff", {"target": "opencode", "query": "authenticate"})]:
                        response = await session.call_tool(name, args)
                        self.assertFalse(response.isError, response)
                        if name in {"search", "pack", "handoff"}:
                            self.assertIn("auth.py", str(response))

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "auth.py").write_text("def authenticate(): return True\n")
            asyncio.run(asyncio.wait_for(check(root), 30))


if __name__ == "__main__":
    unittest.main()
