# Changelog

## Unreleased
- Optional official MCP 1.x/2.x compatibility adapter; explicit structured tool results and expected domain errors, cross-major stdio coverage, venv-safe launcher fragments and fixed-repository Git environment isolation.

## 0.1.0a1
- Initial reference implementation and package/CLI.
- Git-aware content-addressed index, FTS5 search, outlines, bounded context packs, incremental refresh, exact duplicate detection and agent-neutral handoffs.
- Optional MCP SDK server, log compression, tests, benchmark and experimental Blood kernel.

## 0.2.0a2
- Native Blood kernel and watcher upgraded from Blood 0.0.25 to 0.0.28; watcher grants carry the 0.0.28 `source` field.
- CI and docs pinned to the checksum-verified Blood 0.0.28 archive; refreshed verification evidence.
- Merged Dependabot updates: actions/checkout v7, setup-python v7, upload-artifact v7, tree-sitter <0.28. mcp major (>=2) is ignored until the adapter is migrated (it breaks the MCP smoke suite).

## 0.2.0a1
- Blood JSON kernel for deterministic budget planning, lexical scoring and bounded graph expansion, plus versioned C ABI.
- Exact encoding token budgets with reserved capacity, line-range excerpts and chunk hashes, conservative dependency graph, and near-duplicate reports.
- Optional Tree-sitter language grammars, Blood-native filesystem event watch and portable polling fallback, reviewable agent MCP configurations, expanded MCP tools and native parity CI.
