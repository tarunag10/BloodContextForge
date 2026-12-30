"""Source outlines: exact Python AST locations, heuristic other-language declarations."""
import ast
import re

DECLARATION = re.compile(
    r"^\s*(?:(?:export|pub|public|private|protected|static|async|abstract|default|"
    r"declare|priv|unsafe)\s+)*(class|interface|struct|enum|trait|type|fn|func|"
    r"function|def|impl)\s+([\w$]+)"
)
IMPORT = re.compile(r"^\s*(?:import|from|use|require|#include)\b\s*(.+)")
EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".rs", ".go", ".java",
              ".kt", ".swift", ".cs", ".c", ".h", ".cpp", ".hpp", ".blood", ".rb"}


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
                imports.append("." * node.level + (node.module or ""))
        return sorted(symbols, key=lambda s: s["line"]), sorted(set(imports)), "ast"
    from pathlib import PurePosixPath
    if PurePosixPath(path).suffix not in EXTENSIONS:
        return [], [], "text"
    symbols, imports = [], []
    for i, line in enumerate(source.splitlines(), 1):
        match = DECLARATION.match(line)
        if match:
            symbols.append({"kind": match[1], "name": match[2], "line": i, "end_line": None})
        match = IMPORT.match(line)
        if match:
            imports.append(match[1].strip()[:300])
    return symbols, sorted(set(imports)), "heuristic"
