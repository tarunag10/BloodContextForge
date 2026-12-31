# 0.2.0a1 verification

Local Linux x86-64 verification with the official Blood 0.0.28 upstream archive (SHA-256 matched upstream checksum), Clang 19.1.7, Python 3.12, MCP 1.x and optional tokenizer/parser packages:

- Blood check: passed; Blood lint: zero findings.
- Blood VM tests: 6 passed; Blood compiled native tests: 6 passed.
- Built executable and shared library plus generated C header.
- Full host suite: 32 passed with reference backend, 32 passed with native executable and 32 passed with native shared library, all with tokenizer/parser/MCP extras installed.
- Randomized native/reference planner parity, Unicode scoring, graph cycles/invalid edges, source excerpt provenance, exact token count/reserve, local import ambiguity, polling change observation, secret/symlink exclusions, MCP stdio roundtrip, agent config non-mutation, and broken native configuration.
- Python wheel built, installed into a temporary target; version 0.2.0a1 confirmed.

## Synthetic comparison

One 1,000-candidate planning workload and a 203-file synthetic retrieval fixture. Times in milliseconds (median / p95) on this development host:

| Backend | Plan p50 / p95 | Pack with refresh p50 / p95 |
| --- | ---: | ---: |
| Reference | 0.1313 / 0.2347 | 29.427 / 34.8429 |
| Blood process | 1.5609 / 1.8484 | 31.6907 / 40.2841 |
| Blood library | 0.5432 / 0.6862 | 28.1276 / 38.9054 |

All backends recovered the two known relevant files and mandatory instruction file, with identical 700-byte context text against 123,694 Python source bytes. This narrow synthetic comparison does not show a general speedup; serialization and process overhead can outweigh the pure kernel gain. It is not an agent task-success or real-world corpus benchmark.

## Open scope
Broader dependency analysis, full native storage/parsing, per-provider prompt-template token accounting, macOS/ARM native builds, external-agent live integration and production security review are not certified by these tests.

Native watcher follow-up: official Blood watch/walk packages locked to upstream v0.0.28 commit; watcher built with zero lint findings. Linux subprocess emitted ready then refresh on a real file creation; the host integration test also passed with event-driven update and periodic-reconciliation fallback. The expanded test suite includes 33 test cases.

Cross-platform CI caught the test's hard-coded Linux /tmp path versus macOS /private/tmp. The assertion now uses the platform's canonical path and additionally exercises an explicit symlink alias.

## Blood 0.0.28 re-verification

- Native kernel and watcher toolchains bumped to Blood 0.0.28 (watcher `Grant` entries carry the required `source` field for 0.0.28).
- `blood check` passed, `blood lint` zero findings, 6 VM/native kernel tests passed, executable and shared library built with Clang 18.
- Full host suite: 33 passed with the reference backend, 33 passed with the native executable and 33 passed with the native shared library (MCP, tokenizer and Tree-sitter extras installed).
- CI installs the checksum-pinned v0.0.28 linux-x86_64 archive.
