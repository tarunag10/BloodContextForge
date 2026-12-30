# BloodContextForge

**Prepare less context. Preserve the evidence. Spend tokens where they matter.**

BloodContextForge is an independent, local-first repository context preparation engine for AI coding agents. It aims to reduce repeated repository exploration before a prompt reaches a model, rather than simply compressing an oversized prompt afterwards.

**Status: early alpha (0.1.0a1).** A runnable, dependency-free Python reference engine and experimental Blood-native kernel are included. Native performance improvements, strict model-specific token counting and production readiness have not yet been established. This project is not affiliated with anomalyco or any agent vendor.

## Quick start

Requires Python 3.11+, Git, and SQLite with FTS5 support (normally included in Python).

```bash
git clone https://github.com/tarunag10/BloodContextForge.git
cd BloodContextForge
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
cd /path/to/your/repository

contextforge index .
contextforge search "authentication flow"
contextforge map
contextforge pack --query "authentication flow" --budget 12000 --text
contextforge changes --since HEAD~5
contextforge handoff --target opencode --query "authentication flow"
```

Use `contextforge --root /path/to/repo <command>` from anywhere. Indexing requires a Git working tree. `search` and `map` inspect the last index snapshot; rerun `index` after changes. `pack` and `changes` refresh automatically. `HEAD~5` requires sufficient history.

```bash
some-command 2>&1 | contextforge compress
```

Compression marks omitted identical consecutive lines; it conservatively retains lines that look like errors, warnings, credentials or important constraints. It does not redact secrets.

## What works today

| Capability | Implementation |
| --- | --- |
| Repository index | Git-tracked and non-ignored untracked UTF-8 files; local SQLite and FTS5 |
| Source map | Python AST functions/classes/imports; heuristic declarations/import strings in other supported languages |
| Search | Ranked lexical retrieval with path/symbol weighting; no external embeddings |
| Incremental update | SHA-256 content checks, changed-file reparsing and stale record removal |
| Context pack | Deterministic ranked file selection, source hashes, scoped instruction priority and exact-content deduplication |
| Budget | Conservative UTF-8 byte proxy for the context text; **not exact model tokens** |
| Git changes | Changed paths since a verified commit, including working-tree changes and untracked paths |
| Handoff | Versioned portable JSON for eight targets; no agent auto-launch |
| MCP | Optional official Python SDK adapter, local stdio only; stdio integration tested locally |
| Blood | Experimental pure kernel pinned to upstream 0.0.25; compilation/parity/performance pending |

Full-file selection is intentionally simple in this release: large files that do not fit are reported as omitted. Import declarations are not a resolved dependency graph. Relevant files can be missed by lexical retrieval. Exact duplicates are suppressed; semantic overlap is not yet detected.

## How it works

```text
Git working tree
      |
      v
Path + secret exclusion -> SHA-256 -> AST / outlines -> SQLite FTS5
      |                                              |
      |                                              v
      +--> scoped instructions                   ranked candidates
                                                     |
                                                     v
                                         dedup + bounded selection
                                                     |
                                                     v
                                          context pack / handoff / MCP
```

Context packs carry repository-relative paths and SHA-256 hashes, and a revision identifier for the observed HEAD (working-tree contents can differ). They contain untrusted repository text, not new authority for agents. Manual review is necessary before sending context to another service. See [security](SECURITY.md).

## Agent integrations

- [OpenCode](integrations/opencode/README.md)
- [Hermes Agent](integrations/hermes/README.md)
- [Codex](integrations/codex/README.md)
- [Aider](integrations/aider/README.md)
- [Claude Code](integrations/claude-code/README.md)
- [AI Switchboard](integrations/ai-switchboard/README.md)
- [CodeCounsel Repository Factory](integrations/repository-factory/README.md)

These examples use a common portable boundary, not modifications to those projects. No credentials or network services are required.

### MCP server (optional)

```bash
python -m pip install '.[mcp]'
contextforge-mcp --root /absolute/path/to/repo
```

Configure a compatible MCP client for stdio with that executable and arguments. The server is scoped to one Git repository and exposes index, search, repository_map, pack, changes and handoff. It does not launch another agent or open ports.

### Python library

```python
from contextforge import Engine

engine = Engine("/path/to/repository")
engine.index()
pack = engine.pack("authentication flow", budget=12000)
print(pack["text"])
```

## Development and measurements

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python benchmarks/run.py --files 200
```

[Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md) · [Benchmarks](benchmarks/README.md) · [Native Blood](native/blood/README.md) · [Contributing](CONTRIBUTING.md)

## License

MIT. See [LICENSE](LICENSE). Blood is a separate upstream project, licensed under MIT.
