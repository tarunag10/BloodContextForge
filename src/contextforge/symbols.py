"""Precise Python AST, optional local Tree-sitter grammars, labelled fallback."""
import ast
import importlib
import importlib.metadata
import re
from functools import lru_cache
from pathlib import PurePosixPath

DECLARATION = re.compile(
    r"^\s*(?:(?:export|pub|public|private|protected|static|async|abstract|default|"
    r"declare|priv|unsafe)\s+)*(class|interface|struct|enum|trait|type|fn|func|"
    r"function|def|impl)\s+([\w$]+)"
)
IMPORT = re.compile(r"^\s*(?:import|from|use|require|#include)\b\s*(.+)")
EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".rs", ".go", ".java",
              ".kt", ".swift", ".cs", ".c", ".h", ".cpp", ".hpp", ".blood", ".rb"}
GRAMMARS = {".js": ("javascript", "language"), ".jsx": ("javascript", "language"),
            ".mjs": ("javascript", "language"), ".cjs": ("javascript", "language"),
            ".ts": ("typescript", "language_typescript"), ".tsx": ("typescript", "language_tsx"),
            ".rs": ("rust", "language"), ".go": ("go", "language"), ".java": ("java", "language"),
            ".c": ("c", "language"), ".h": ("c", "language"),
            ".cpp": ("cpp", "language"), ".hpp": ("cpp", "language")}
DECLARATIONS = {"function_declaration", "method_declaration", "method_definition",
                "function_definition", "function_item", "class_declaration", "class_definition",
                "interface_declaration", "struct_item", "enum_item", "trait_item",
                "type_alias_declaration", "type_spec", "struct_specifier", "enum_specifier",
                "record_declaration", "enum_declaration", "constructor_declaration"}
IMPORTS = {"import_statement", "import_declaration", "use_declaration", "preproc_include",
           "export_statement"}


def parser_signature():
    versions = ["outline-v2"]
    for name in ["tree-sitter", *sorted({"tree-sitter-" + value[0] for value in GRAMMARS.values()})]:
        try:
            versions.append(name + "=" + importlib.metadata.version(name))
        except importlib.metadata.PackageNotFoundError:
            pass
    return ";".join(versions)


@lru_cache(maxsize=20)
def _language(suffix):
    if suffix not in GRAMMARS:
        return None
    try:
        from tree_sitter import Language
        name, function = GRAMMARS[suffix]
        return Language(getattr(importlib.import_module("tree_sitter_" + name), function)())
    except (ImportError, AttributeError, TypeError, ValueError):
        return None


def _tree_outline(suffix, source):
    lang = _language(suffix)
    if lang is None:
        return None
    from tree_sitter import Parser
    raw = source.encode()
    tree = Parser(lang).parse(raw)
    symbols, imports, stack = [], [], [tree.root_node]
    while stack:
        node = stack.pop()
        if node.type in DECLARATIONS:
            name = node.child_by_field_name("name")
            if name is None:
                d = node.child_by_field_name("declarator")
                while d is not None:
                    if d.type in {"identifier", "field_identifier"}:
                        name = d
                        break
                    d = d.child_by_field_name("declarator")
            if name is not None:
                symbols.append({"name": raw[name.start_byte:name.end_byte].decode(),
                                "kind": node.type, "line": node.start_point.row + 1,
                                "end_line": node.end_point.row + (1 if node.end_point.column else 0)})
        if node.type in IMPORTS:
            if node.type != "export_statement" or node.child_by_field_name("source") is not None:
                imports.append(raw[node.start_byte:node.end_byte].decode()[:1000])
        stack.extend(reversed(node.named_children))
    return sorted(symbols, key=lambda sym:(sym["line"],sym["name"])), sorted(set(imports)), (
        "tree-sitter-partial" if tree.root_node.has_error else "tree-sitter")


def outline(path: str, source: str) -> tuple[list[dict], list[str], str]:
    if path.endswith(".py"):
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            return [], [], "unparsed"
        symbols, imports = [], []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols.append({"name": node.name,
                                "kind": "class" if isinstance(node, ast.ClassDef) else "function",
                                "line": node.lineno, "end_line": node.end_lineno})
            elif isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append("." * node.level + node.module)
                else:
                    imports.extend("." * node.level + a.name for a in node.names)
        return sorted(symbols, key=lambda s: s["line"]), sorted(set(imports)), "ast"
    suffix = PurePosixPath(path).suffix
    if suffix not in EXTENSIONS:
        return [], [], "text"
    parsed = _tree_outline(suffix, source)
    if parsed is not None:
        return parsed
    symbols, imports = [], []
    for i, line in enumerate(source.splitlines(), 1):
        match = DECLARATION.match(line)
        if match:
            symbols.append({"kind": match[1], "name": match[2], "line": i, "end_line": None})
        match = IMPORT.match(line)
        if match:
            imports.append(match[1].strip()[:300])
    return symbols, sorted(set(imports)), "heuristic"
