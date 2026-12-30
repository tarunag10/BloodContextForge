import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from contextforge import Engine, ForgeError, compress_output
from contextforge.symbols import outline
from contextforge.cli import main


class RepoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write(".gitignore", "ignored.py\n")
        self.write("AGENTS.md", "Never change public contracts.\n")
        self.write("src/auth.py", "from app import Session\ndef authenticate(user):\n    return Session(user)\n")
        self.write("src/AGENTS.md", "Use Session tests.\n")
        self.write("other/AGENTS.md", "Other scope only.\n")
        self.write("misc.py", "def paint():\n    return 'blue'\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")
        self.engine = Engine(self.root)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, path, content):
        out = self.root / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")

    def test_index_search_map(self):
        first = self.engine.index()
        self.assertEqual(first["updated"], 6)
        self.assertEqual(self.engine.index()["unchanged"], 6)
        result = self.engine.search("authenticate")[0]
        self.assertEqual(result["path"], "src/auth.py")
        self.assertEqual(result["symbols"][0]["line"], 2)
        self.assertEqual(result["imports"], ["app"])
        self.assertEqual(len(self.engine.repository_map()), 6)

    def test_incremental_delete_update(self):
        self.engine.index()
        self.write("src/auth.py", "def logout():\n    pass\n")
        (self.root / "misc.py").unlink()
        stats = self.engine.index()
        self.assertEqual(stats["updated"], 1)
        self.assertEqual(stats["removed"], 1)
        self.assertEqual(self.engine.search("authenticate"), [])
        self.assertEqual(self.engine.search("logout")[0]["path"], "src/auth.py")

    def test_exclusions(self):
        self.write(".env", "TOKEN=foo")
        self.write("ignored.py", "ignoredword")
        self.write("secrets.json", "{}")
        self.write("suspicious.txt", 'api_key = "abcdefghijklm"')
        self.write("huge.txt", "x" * (512 * 1024 + 1))
        (self.root / "binary").write_bytes(b"\0\x01")
        if hasattr(os, "symlink"):
            (self.root / "link.py").symlink_to(self.root / "src/auth.py")
        self.engine.index()
        paths = {row["path"] for row in self.engine.repository_map()}
        self.assertEqual(len(paths), 6)

    def test_budget_scope_dedup(self):
        self.write("src/copy.py", (self.root / "src/auth.py").read_text())
        pack = self.engine.pack("authenticate", 1500)
        self.assertEqual(pack["used"], len(pack["text"].encode()))
        self.assertLessEqual(pack["used"], 1500)
        self.assertIn("AGENTS.md", pack["included"])
        self.assertIn("src/AGENTS.md", pack["included"])
        self.assertNotIn("other/AGENTS.md", pack["included"])
        self.assertTrue(any(x["reason"] == "duplicate" for x in pack["omitted"]))
        self.assertTrue(all(json.loads(line)["sha256"] for line in pack["text"].splitlines()[1:]))

    def test_rules_fail_closed(self):
        self.write("AGENTS.md", "Required instruction " * 100)
        with self.assertRaisesRegex(ForgeError, "instructions"):
            self.engine.pack("authenticate", 300)

    def test_unindexable_instruction_fails_closed(self):
        self.write("AGENTS.md", "x" * (512 * 1024 + 1))
        with self.assertRaisesRegex(ForgeError, "instruction file"):
            self.engine.pack("authenticate")

    def test_unicode_budget(self):
        self.write("unicode.py", "# 東京 authentication\n" * 100)
        pack = self.engine.pack("authentication", 750)
        self.assertLessEqual(len(pack["text"].encode()), 750)

    def test_changes_handoff(self):
        self.write("new.py", "def tokenise(): pass")
        changes = self.engine.changes("HEAD")
        self.assertIn("new.py", changes["paths"])
        self.assertEqual(self.engine.handoff("opencode", "authenticate")["target"], "opencode")
        with self.assertRaises(ForgeError):
            self.engine.changes("--help")
        with self.assertRaises(ForgeError):
            self.engine.handoff("invalid")

    def test_removed_secret_before_pack(self):
        self.engine.index()
        self.write("src/auth.py", 'api_key = "abcdefghijklm"')
        pack = self.engine.pack("authenticate")
        self.assertNotIn("src/auth.py", pack["included"])
        self.assertNotIn("abcdefghijklm", pack["text"])

    def test_malformed_query(self):
        self.engine.index()
        self.assertEqual(self.engine.search('"* OR (') , [])
        with self.assertRaises(ForgeError):
            self.engine.search("auth", 0)

    def test_cache_symlink(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / ".contextforge").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ForgeError):
            self.engine.index()
        self.assertFalse((outside / "index.sqlite3").exists())

    def test_cli(self):
        self.assertEqual(main(["--root", str(self.root), "index"]), 0)
        self.assertEqual(main(["--root", str(self.root), "search", "authenticate"]), 0)


class UnitTests(unittest.TestCase):
    def test_compress(self):
        text = "progress tracking in long running operation\n" * 20 + "ERROR\nERROR\n"
        result = compress_output(text)
        self.assertEqual(result["omitted_lines"], 19)
        self.assertIn("ERROR\nERROR\n", result["text"])
        self.assertLess(result["output_bytes"], result["input_bytes"])

    def test_compress_no_increase(self):
        self.assertEqual(compress_output("x\nx\n")["text"], "x\nx\n")

    def test_outline(self):
        self.assertEqual(outline("broken.py", "def")[2], "unparsed")
        symbols, imports, parser = outline("a.ts", "export interface User {}\nimport x from 'x'")
        self.assertEqual(symbols[0]["name"], "User")
        self.assertIn(parser, {"heuristic", "tree-sitter", "tree-sitter-partial"})
        self.assertTrue(imports)


if __name__ == "__main__":
    unittest.main()
