import hashlib
import importlib.util
import json
import os
import random
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from contextforge import Engine, ForgeError
from contextforge.budget import Budget
from contextforge.integrations import agent_config
from contextforge.native import Backend, NativeError, reference, request
from contextforge.symbols import outline


class AdvancedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        self.engine = Engine(self.root)

    def write(self,p,t):
        out=self.root/p
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(t,encoding="utf-8")

    def test_dependency_graph_and_expansion(self):
        self.write("src/app.py","import helpers\ndef authenticate(): return helpers.session()\n")
        self.write("src/helpers.py","def session(): return 42\n")
        self.write("src/irrelevant.py","def paint(): return 0\n")
        self.engine.index()
        graph=self.engine.graph()
        self.assertEqual(graph["edges"][0]["target"],"src/helpers.py")
        pack=self.engine.pack("authenticate",5000)
        self.assertIn("src/helpers.py",pack["included"])
        self.assertNotIn("src/irrelevant.py",pack["included"])
        self.assertNotIn("src/helpers.py",self.engine.pack("authenticate",5000,dependency_depth=0)["included"])

    def test_ambiguous_dependency_not_guessed(self):
        self.write("app.py","import helpers\n")
        self.write("helpers.py","def foo(): pass")
        self.write("src/helpers.py","def bar(): pass")
        self.engine.index()
        self.assertEqual(self.engine.graph()["edges"],[])
        self.assertEqual(self.engine.graph()["unresolved"][0]["reason"],"ambiguous")

    def test_relative_imports(self):
        self.write("src/pkg/a.py","from . import b\n")
        self.write("src/pkg/b.py","def fn(): pass\n")
        self.engine.index()
        self.assertEqual(self.engine.graph()["edges"][0]["target"],"src/pkg/b.py")

    def test_js_dependency(self):
        self.write("ui/main.ts","import { x } from './module';\nexport function render() { return x; }")
        self.write("ui/module.ts","export const x = 2;")
        self.engine.index()
        self.assertEqual(self.engine.graph()["edges"][0]["target"],"ui/module.ts")

    def test_large_file_chunk_provenance(self):
        content="".join(f"# unrelated comment {i}\n" for i in range(300))+"def authenticate():\n    return 'yes'\n"
        self.write("large.py",content)
        self.write("AGENTS.md","Keep provenance.\n")
        pack=self.engine.pack("authenticate",1200)
        self.assertIn("large.py",pack["included"])
        self.assertTrue(pack["chunks"])
        for row in map(json.loads,pack["text"].splitlines()[1:]):
            if row["path"]=="large.py":
                self.assertEqual(row["sha256"],hashlib.sha256(content.encode()).hexdigest())
                excerpt="".join(content.splitlines(keepends=True)[row["start_line"]-1:row["end_line"]])
                self.assertEqual(row["text"],excerpt)
                self.assertEqual(row["chunk_sha256"],hashlib.sha256(excerpt.encode()).hexdigest())
                self.assertIn("authenticate",row["text"])
        self.assertLessEqual(pack["used"],1200)

    def test_near_duplicates_report_only(self):
        text="def first():\n    return [alpha, beta, gamma, delta, epsilon, zeta, omega, sigma, tau]\n"
        self.write("one.py",text)
        self.write("two.py",text.replace("first","second"))
        self.write("three.py",text)
        self.engine.index()
        report=self.engine.duplicates(threshold=0.6)
        self.assertTrue(report["exact"])
        self.assertTrue(report["near"])
        self.assertEqual(report["sampled"],3)

    def test_watch_updates(self):
        self.write("a.py","def a(): pass")
        from unittest.mock import patch
        with patch.dict(os.environ, {"CONTEXTFORGE_WATCHER": ""}):
            watcher=self.engine.watch(.25,2)
            self.assertEqual(next(watcher)["updated"],1)
            self.write("a.py","def b(): pass")
            self.assertEqual(next(watcher)["updated"],1)
            with self.assertRaises(StopIteration):
                next(watcher)

    @unittest.skipUnless(os.getenv("CONTEXTFORGE_WATCHER"), "native watcher not configured")
    def test_native_event_updates(self):
        self.write("a.py","def a(): pass")
        watcher=self.engine.watch(10,2)
        self.addCleanup(watcher.close)
        first=next(watcher)
        self.assertEqual(first["watch_backend"],"blood-events")
        self.write("a.py","def changed(): pass")
        event=next(watcher)
        self.assertEqual(event["trigger"],"refresh")
        self.assertEqual(event["updated"],1)
        with self.assertRaises(StopIteration):
            next(watcher)

    def test_reserved_budget(self):
        self.write("a.py","def a(): pass")
        pack=self.engine.pack("a",800,reserve=400)
        self.assertLessEqual(pack["used"]+pack["reserve"],800)
        with self.assertRaises(ForgeError):
            self.engine.pack("a",256,reserve=255)

    @unittest.skipUnless(importlib.util.find_spec("tiktoken"),"optional tokenizer missing")
    def test_exact_token_budget(self):
        self.write("a.py","def authenticate():\n    return '東京 café 🤖'\n")
        self.write("AGENTS.md","Review all source.\n")
        pack=self.engine.pack("authenticate",300,encoding="cl100k_base",reserve=50)
        self.assertEqual(pack["budget_unit"],"tokens")
        self.assertEqual(pack["used"],Budget("cl100k_base").count(pack["text"]))
        self.assertLessEqual(pack["used"]+50,300)
        self.assertIn("a.py",pack["included"])

    @unittest.skipUnless(importlib.util.find_spec("tree_sitter_typescript"),"parsers extra missing")
    def test_precise_tree_sitter_outline(self):
        symbols,imports,kind=outline("ui.ts","import x from './x';\nexport interface Person { name: string }\nexport function paint() {\n return x;\n}")
        self.assertEqual(kind,"tree-sitter")
        self.assertIn("Person",[s["name"] for s in symbols])
        paint=next(s for s in symbols if s["name"]=="paint")
        self.assertEqual((paint["line"],paint["end_line"]),(3,5))
        self.assertTrue(imports)

    def test_configs_not_written(self):
        config=agent_config("codex",self.root)
        parsed=tomllib.loads(config["config"])
        self.assertEqual(parsed["mcp_servers"]["contextforge"]["args"][-1],"mcp")
        self.assertIn("servers",agent_config("opencode",self.root)["config"]["mcp"])
        self.assertIn("contextforge",agent_config("hermes",self.root)["config"]["mcp_servers"])
        self.assertIn("contextforge",agent_config("claude-code",self.root)["config"]["mcpServers"])
        native=agent_config("claude-code",self.root,native="/tmp/kernel")["config"]["mcpServers"]["contextforge"]["args"]
        self.assertIn("--native",native)
        self.assertIn(str(Path("/tmp/kernel").resolve()),native)
        # macOS resolves /tmp to /private/tmp; verify a real symlink alias too.
        real=self.root/"actual-kernel"
        real.touch()
        alias=self.root/"kernel-alias"
        alias.symlink_to(real)
        config=agent_config("claude-code",self.root,native=str(alias))["config"]["mcpServers"]["contextforge"]["args"]
        self.assertIn(str(real.resolve()),config)
        self.assertFalse((self.root/".mcp.json").exists())


class KernelParity(unittest.TestCase):
    def test_randomized_budget_parity(self):
        backend=Backend()
        rng=random.Random(391)
        for _ in range(40):
            n=rng.randrange(1,45)
            entries=[dict(id=i,cost=rng.randrange(0,200),group=rng.randrange(0,8),required=i<2) for i in range(n)]
            req=request("plan",entries=entries,budget=rng.randrange(20,1200),overhead=10)
            self.assertEqual(backend.call(req),reference(req))

    def test_graph_parity(self):
        backend=Backend()
        req=request("expand",node_count=5,depth=3,seeds=[0],edges=[{"source":0,"target":1},{"source":1,"target":2},{"source":2,"target":0},{"source":2,"target":3},{"source":3,"target":4}])
        self.assertEqual(backend.call(req),reference(req))
        self.assertEqual(backend.call(request("expand",node_count=1,depth=1,seeds=[4]))["ok"],False)

    def test_unicode_score_parity(self):
        req=request("score",terms=["東京","auth"],texts=["東京 auth","auth auth","other",""])
        self.assertEqual(Backend().call(req),reference(req))

    def test_broken_config_does_not_fallback(self):
        from unittest.mock import patch
        with patch.dict(os.environ, {"CONTEXTFORGE_NATIVE_LIBRARY": ""}):
            with self.assertRaises(NativeError):
                Backend(executable="/nonexistent-contextforge-kernel").call(request("plan"))

    def test_invalid_inputs(self):
        b=Backend()
        self.assertFalse(b.call(request("plan",budget=1,overhead=2))["ok"])
        self.assertFalse(b.call(request("bogus"))["ok"])


if __name__=="__main__":
    unittest.main()
