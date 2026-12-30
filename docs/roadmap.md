# Engineering roadmap

## Phase 1: portable reference (current)
- CLI, Python library, Git-aware index, AST/heuristic map, lexical ranking, scoped instructions, digest deduplication, budgeted export, Git changes, conservative log compression, portable handoff.
- Explicit missing capabilities: exact tokens, true incremental filesystem watch, dependency graph, chunk-level retrieval, native distribution, end-to-end agent tests.

## Phase 2: Blood core
- Pin and compile upstream Blood; run check, lint and native tests.
- Use reviewed first-party walk/tree_sitter/regex packages where appropriate; prototype change detection, bounded chunk planner and inverted index.
- Implement versioned subprocess protocol. Match reference results for deterministic synthetic and real fixtures, including invalid encodings, symlinks and Unicode.
- Benchmark before replacing any reference stage. Separate cold index, unchanged refresh, one-file update, retrieval and packing.
- Resolve module imports and build forward/reverse dependency edges with confidence and provenance, never hidden guesses.

## Phase 3: retrieval and evaluation
- Source chunks with exact line ranges, symbol context and graph expansion.
- Model-specific tokenizer adapters with exact accounting of wrappers and reserved prompt budget.
- Rank by task relevance and lexical/structural evidence; compare against grep, whole-repo context and naive compression.
- Add near-duplicate detection with collision-aware evidence and mandatory-instruction preservation.
- Evaluate recall/precision on labelled tasks, omitted critical context, agent task success, token cost and p50/p95 latency.

## Phase 4: distribution
- Stable CLI schema, native ABI/FFI, reproducible releases and supported Linux/macOS builds.
- MCP conformance test, agent-specific smoke tests and version pinning.
- AI Switchboard connector to prepare context before compression/routing.
- Hermes/OpenCode/Codex/Aider/Claude Code workflows, and Repository Factory opt-in templates.
- Threat model refresh, malicious-repository tests, dependency/secret scans, signed release provenance, cache retention controls.
