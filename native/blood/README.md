# Blood native kernel

Pinned upstream compiler: **0.0.25**. Reference boundary: versioned JSON requests for `plan`, `score`, and `expand`. The algorithms have no filesystem or network capability. The executable only uses stdio. The shared library exposes a caller-owned-buffer C ABI (version 1). No raw repository access or credentials are passed to the native kernel.

```sh
# With official Blood and Clang 16+ installed, from repository root
bash scripts/build-native.sh
export CONTEXTFORGE_NATIVE="$PWD/native/blood/build/contextforge-native"
export CONTEXTFORGE_WATCHER="$PWD/native/blood/build/contextforge-watch"
# or use the shared library (do not set both)
# export CONTEXTFORGE_NATIVE_LIBRARY="$PWD/native/blood/build/libcontextforge.so"
contextforge backend
```

Use `blood test --engine vm` in this directory when a native linker is unavailable. The CI workflow tests actual executable and shared library separately, including randomized reference comparisons.

Blood is pre-alpha; the compiler and ABI are pinned and this remains an early-alpha integration. No network or cryptographic Blood packages are used. Python provides trusted Git discovery, SQLite FTS5, language parsing, tokenizer adapters and MCP. Native performance claims require measured real workloads. Native configuration is explicit and fails loudly on errors; without it the deterministic reference is used.

### ABI
`contextforge_abi_version() -> uint32_t`, `contextforge_fits(uint64_t, uint64_t, uint64_t) -> uint32_t`, and `contextforge_process_json(const uint8_t*, size_t, uint8_t*, size_t) -> int64_t`. The JSON call returns bytes written, -1 for malformed input, -2 for insufficient buffer. Input/output must be disjoint, valid caller-owned buffers. Use the generated C header and ABI version check. See `src/contextforge/native.py` for protocol and host-side constraint validation.
