# Event watcher

Pinned Blood 0.0.28 `watch` and `walk` packages (lockfile pins their upstream commit and package hashes). On Linux the package uses inotify. The executable emits only bounded control lines: `ready`, `refresh`, or `overflow`. No source or path contents are emitted.

The host starts it on the authorised Git root, rescans after events, reconciles periodically to cover missed changes/Git metadata, and treats overflow as a rescan plus watcher restart. Cache writes and common generated directory names are ignored. It is an opt-in local process, not a daemon or network listener. Linux end-to-end verification is included; other platforms require validation.

Build with `bash scripts/build-native.sh` and configure `CONTEXTFORGE_WATCHER` to the absolute path of `native/blood/build/contextforge-watch`. The default portable polling watcher remains available without Blood.
