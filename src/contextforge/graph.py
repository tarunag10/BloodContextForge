"""Conservative local dependency resolution; ambiguity remains explicit."""
import posixpath
import re
from pathlib import PurePosixPath

JS_SPEC = re.compile(r"(?:from\s*|require\s*\(\s*|import\s*)['\"]([^'\"]+)['\"]")
C_SPEC = re.compile(r'"([^"]+)"')
JS_EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")


def build_graph(rows):
    paths = {row["path"] for row in rows}
    modules = {}
    for p in sorted(paths):
        if p.endswith(".py"):
            stem = p[:-3]
            if stem.endswith("/__init__"):
                stem = stem[:-9]
            for key in {stem.replace("/", "."), stem.removeprefix("src/").replace("/", ".")}:
                modules.setdefault(key, set()).add(p)
    edges, unresolved = [], []
    for row in rows:
        source = row["path"]
        suffix = PurePosixPath(source).suffix
        for spec in row["imports"]:
            candidates = set()
            if suffix == ".py":
                name = spec
                if name.startswith("."):
                    n = len(name) - len(name.lstrip("."))
                    parent = list(PurePosixPath(source).parent.parts)
                    if parent[:1] == ["src"]:
                        parent = parent[1:]
                    if n <= len(parent):
                        name = ".".join(parent[:len(parent)-n+1] + ([name[n:]] if name[n:] else []))
                    else:
                        name = ""
                candidates = modules.get(name, set()).copy()
            elif suffix in JS_EXTENSIONS:
                match = JS_SPEC.search(spec if spec.startswith(("import", "export", "require")) else "import " + spec)
                if match and match[1].startswith("."):
                    base = posixpath.normpath(posixpath.join(posixpath.dirname(source), match[1]))
                    choices = [base, *[base + ext for ext in JS_EXTENSIONS],
                               *[base + "/index" + ext for ext in JS_EXTENSIONS]]
                    candidates = set(choices) & paths
            elif suffix in (".c", ".h", ".cpp", ".hpp"):
                match = C_SPEC.search(spec)
                if match:
                    candidates = {posixpath.normpath(posixpath.join(posixpath.dirname(source), match[1]))} & paths
            if len(candidates) == 1:
                target = next(iter(candidates))
                if source != target:
                    edges.append({"source": source, "target": target, "import": spec,
                                  "confidence": "unique-local-path"})
            else:
                unresolved.append({"source": source, "import": spec,
                                   "reason": "ambiguous" if candidates else "unresolved"})
    return {"nodes": sorted(paths), "edges": edges, "unresolved": unresolved}
