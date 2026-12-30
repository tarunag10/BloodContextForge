# Blood-native kernel (experimental)

This is the first isolated native kernel, not the production index engine or a drop-in replacement for SQLite FTS5. It provides bounded-addition and literal-match scoring primitives. The literal score is deliberately not a BM25-compatible score.

Pin: Blood 0.0.25. Follow the [official toolchain setup](https://github.com/anomalyco/blood/tree/v0.0.25) on a supported host. Blood is pre-alpha; the compiler and its packages may change, and upstream warns that cryptography and TLS are unaudited. We do not use those facilities.

```sh
cd native/blood
blood test
blood check
blood lint
```

The compiler is not available in the reference implementation's development environment; these native tests are **not yet verified**. A manually dispatched CI workflow is included. Do not advertise performance or ABI stability until native compilation, parity tests, benchmarks and review pass.

Next: implement a line-window planner, byte-budget packing, deterministic hashing via reviewed libraries, optional tree-sitter extraction, then a process boundary with versioned JSON. Native library/FFI exports come only after ownership and error contract review.
