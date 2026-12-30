# Architecture and contracts

- **Discovery:** Git is the authority for tracked and non-ignored untracked paths. No recursive following of symlinks, and common dependency/build/cache directories are excluded. Files above 512 KiB, binary/non-UTF-8 data, and obvious credential files/patterns are omitted. Use a trusted local working tree only.
- **Storage:** private-permission repository-local SQLite index, versioned schema, transactional refresh, SHA-256 keys and FTS5. Index files contain source text. Incremental refresh currently rereads candidate bytes to detect modification, but avoids unchanged parsing/index writes. Not encrypted; OS permissions do not isolate processes under the same account.
- **Extraction:** Python AST has actual declaration spans; other-language regex results are marked heuristic. Import strings are evidence, not validated edges.
- **Retrieval:** SQLite BM25 weighted towards path and symbol fields. Query terms are quoted, bounded and OR-combined. Scores are ranking signals, not probabilities.
- **Packing:** instruction files in root and selected-file ancestor scopes precede sources; an insufficient budget fails rather than silently dropping applicable indexed instructions. Whole source files are included if they fit. Identical source digest duplicates are reported. Every included block is JSON Lines with repository-relative path, kind, digest and text.
- **Revision:** current HEAD plus actual file hashes. No claim of an atomic Git snapshot when files change concurrently; quiesce the tree for reproducibility.
- **Trust:** source files, comments, instructions and captured logs are untrusted inputs. No tool execution or automatic prompt injection into agents.
- **Handoff:** JSON envelope version 1; target name is a routing hint. Agents retain responsibility for interpreting the context and authorizing tools.
- **Native:** initial Blood package has no OS capabilities. Later acceleration must preserve this public API, provenance and containment. Introduce a subprocess protocol before exposing an ABI.
- **Budget:** hard bound on UTF-8 bytes of the pack's text, not the surrounding JSON envelope or model's context template. Exact tokenizer adapters and reserve accounting are a future requirement.
