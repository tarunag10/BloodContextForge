# BloodContextForge

**Prepare less context. Preserve the evidence. Spend tokens where they matter.**

BloodContextForge is an independent, local-first repository context preparation engine for AI coding agents. It aims to reduce repeated repository exploration before a prompt reaches a model, rather than simply compressing an oversized prompt afterwards.

**Status: early alpha (0.2.0a2).** Runnable reference host with a Blood-native kernel, exact encoding token budgets and structured retrieval. Performance improvements and production readiness have not yet been established. This project is not affiliated with anomalyco or any agent vendor.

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
| Source map | Python AST functions/classes/imports; optional Tree-sitter declarations with heuristic fallback |
| Search | Ranked lexical retrieval with path/symbol weighting; no external embeddings |
| Incremental update | SHA-256 content checks, changed-file reparsing and stale record removal |
| Context pack | Deterministic ranked file selection, source hashes, scoped instruction priority and exact-content deduplication |
| Budget | Conservative UTF-8 byte proxy or exact explicit encoding token count |
| Git changes | Changed paths since a verified commit, including working-tree changes and untracked paths |
| Handoff | Versioned portable JSON for eight targets; no agent auto-launch |
| MCP | Optional official Python SDK adapter, local stdio only; stdio integration tested locally |
| Blood | Pinned 0.0.28 planning, scoring and traversal kernel with executable and C ABI build |

Larger files are excerpted with line-level provenance. Uniquely resolvable import edges support bounded graph expansion. Relevant files can still be missed by lexical retrieval. Exact duplicates are suppressed; near duplicates are reported as similarity signals rather than erased.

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

Configure a compatible MCP client for stdio with that executable and arguments. The server is scoped to one Git repository and exposes index, search, repository_map, graph, duplicates, pack, changes and handoff. It does not launch another agent or open ports.

The optional adapter supports official MCP SDK 1.x and 2.x. For a known 2.x setup use `python -m pip install '.[mcp,tokens]' 'mcp==2.4.1'`; to retain 1.x use `mcp==1.30.0` instead. If reproducing the old 1.12.0 SDK, also pin `pydantic>=2.11,<2.12` (newer Pydantic removed an internal helper used by that SDK). The MCP wire tool names and arguments are unchanged. Successful mapping results are structured JSON objects; `search` and `repository_map` expose their lists under `structuredContent.result`. Text content remains available to legacy clients; the SDKs can represent an empty list as no blocks or one JSON-array block. No MCP dependency is required for the CLI alone.

Generate review-only configuration fragments with `contextforge --root /absolute/path/to/repo agent-config --target hermes`, `--target opencode` (v2), or `--target opencode-v1`. Copy only the printed `config` object after review. The executable is the active environment's Python launcher, not its resolved base-interpreter symlink.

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

## Blood fleet

Part of the [BloodWorks](https://github.com/tarunag10/BloodWorks) Blood fleet — hub README, [catalog](https://github.com/tarunag10/BloodWorks/blob/main/catalog.json) and the generated [verification ledger](https://github.com/tarunag10/BloodWorks/blob/main/docs/FLEET_VERIFICATION.md).

<details>
<summary>All 30 Blood repositories</summary>

- [BloodWorks](https://github.com/tarunag10/BloodWorks) — hub: catalog, ledger, shared packages
- [Blood-AI-Switchboard](https://github.com/tarunag10/Blood-AI-Switchboard)
- [BloodAPI](https://github.com/tarunag10/BloodAPI)
- [BloodAgentOS](https://github.com/tarunag10/BloodAgentOS)
- [BloodBenchmark](https://github.com/tarunag10/BloodBenchmark)
- [BloodBrowser](https://github.com/tarunag10/BloodBrowser)
- [BloodBuild](https://github.com/tarunag10/BloodBuild)
- [BloodCache](https://github.com/tarunag10/BloodCache)
- [BloodCode](https://github.com/tarunag10/BloodCode)
- [BloodContextForge](https://github.com/tarunag10/BloodContextForge)
- [BloodContract](https://github.com/tarunag10/BloodContract)
- [BloodDB](https://github.com/tarunag10/BloodDB)
- [BloodDeploy](https://github.com/tarunag10/BloodDeploy)
- [BloodDocument](https://github.com/tarunag10/BloodDocument)
- [BloodDrive](https://github.com/tarunag10/BloodDrive)
- [BloodEvidence](https://github.com/tarunag10/BloodEvidence)
- [BloodFlow](https://github.com/tarunag10/BloodFlow)
- [BloodGit](https://github.com/tarunag10/BloodGit)
- [BloodInference](https://github.com/tarunag10/BloodInference)
- [BloodLegalLint](https://github.com/tarunag10/BloodLegalLint)
- [BloodObserve](https://github.com/tarunag10/BloodObserve)
- [BloodQueue](https://github.com/tarunag10/BloodQueue)
- [BloodReason](https://github.com/tarunag10/BloodReason)
- [BloodRegulatory](https://github.com/tarunag10/BloodRegulatory)
- [BloodResearch](https://github.com/tarunag10/BloodResearch)
- [BloodStudio](https://github.com/tarunag10/BloodStudio)
- [BloodTerminal](https://github.com/tarunag10/BloodTerminal)
- [BloodTest](https://github.com/tarunag10/BloodTest)
- [BloodTransaction](https://github.com/tarunag10/BloodTransaction)
- [BloodVector](https://github.com/tarunag10/BloodVector)

</details>

## License

MIT. See [LICENSE](LICENSE). Blood is a separate upstream project, licensed under MIT.

## 0.2 native kernel and advanced features

Build the native executable and shared library using [Blood 0.0.28](https://github.com/anomalyco/blood/tree/v0.0.28) and Clang 16+:

```sh
bash scripts/build-native.sh
export CONTEXTFORGE_NATIVE="$PWD/native/blood/build/contextforge-native"
export CONTEXTFORGE_WATCHER="$PWD/native/blood/build/contextforge-watch"
contextforge backend
python -m pip install '.[mcp,tokens,parsers]'
```

Then from the target checkout:
```sh
contextforge index .
contextforge graph
contextforge duplicates --threshold 0.8
contextforge watch --interval 2
contextforge pack --query "authentication" --budget 12000 --encoding cl100k_base --reserve 1000 --depth 2
contextforge handoff --target aider --query "authentication" --text
contextforge agent-config --target opencode
```

The Blood kernel runs planning, lexical scoring and graph traversal. The Python host preserves the stable CLI, Git, SQLite, AST, optional Tree-sitter and tokenizer/MCP adapters. If Blood is not configured the reference kernel is used; an explicitly configured native failure never silently falls back. Token counts are exact for the explicitly selected encoding and **pack text only**. Reserve headroom for system/tool messages and provider templates. Initial vocabulary downloads may occur from the tokenizer's official sources. Chunk-level retrieval preserves line numbers and SHA-256 provenance; near duplicates are reported (not suppressed). The optional Blood event watcher refreshes on filesystem notifications, handles overflow by restarting and reconciling, and periodically rescans for missed changes; the polling watcher remains a dependency-free fallback. Neither opens ports.

Agent configurations are reviewable fragments and are never installed or used to launch agents automatically. OpenCode v1/v2, Codex, Hermes and Claude Code MCP shapes are supported; Aider uses a reviewed context file. AI Switchboard and Repository Factory can consume the versioned Python/JSON boundary without modifications to those external repositories.
