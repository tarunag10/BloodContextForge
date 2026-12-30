# Engineering roadmap

## Phase 1: reference baseline (delivered)
Git-aware index, AST/heuristic map, lexical FTS5 retrieval, scoped instructions, digest dedup, byte-budget export, Git changes, conservative log reduction, portable handoffs, CLI and MCP.

## Phase 2: native core (delivered in 0.2 alpha)
Pinned Blood 0.0.25 compiled executable and shared library. JSON protocol for planning, line scoring and dependency traversal, safe bounded buffers, reference parity tests and native CI. Host remains responsible for Git discovery, SQLite, parsing and tokenization. This is not a full Blood rewrite.

## Phase 3: structural retrieval (delivered in 0.2 alpha)
Line-level excerpts and hashes, conservative forward/reverse local import expansion, optional Tree-sitter parsers, exact encoding tokenizer and reserve accounting, bounded near-duplicate reporting, Blood-native event watch with periodic reconciliation, portable polling fallback and labelled synthetic benchmarking.

## Phase 4: agent interoperability (partially delivered)
Reviewable OpenCode v1/v2, Codex, Claude Code and Hermes configuration fragments; Aider read-only context workflow; AI Switchboard and Repository Factory Python/JSON integration contract. The MCP server has integration tests. Running live smoke tests against each external agent and integrating changes into existing external repositories remain separate work.

## Remaining production milestones
- Blood-native storage/indexing backend and AST/grammar pipeline where mature upstream APIs permit; retain audited SHA-256 and proven tokenizer libraries. Validate native watcher on supported non-Linux hosts.
- Exact provider chat-template overhead accounting, dependency resolution beyond uniquely resolved local imports, semantic duplication checks with safety/evidence review.
- Representative public corpus and task-completion benchmarks, memory profiling, independent security review and cache retention controls.
- Cross-platform native release automation, signed provenance, macOS and ARM64 native CI, installation packaging and live agent compatibility.
- No speed or production-readiness claims until those checks support them.
