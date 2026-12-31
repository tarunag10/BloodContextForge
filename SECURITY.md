# Security

This is an early alpha. Index only repositories you trust and are authorised to process. No remote access or telemetry is implemented. The SQLite cache keeps **plaintext source**, including potentially sensitive material. On POSIX it is created with owner-only permissions; repository owners and same-user processes can still read it. Do not commit or share it.

Known path and content filters reduce accidental indexing of secrets, but cannot detect every credential, arbitrary filename, confidential document or malicious repository. A file that becomes excluded is removed logically on refresh; this is not guaranteed forensic erasure from SQLite pages, backups or filesystem snapshots. Do not rely on the tool as a secret scanner or data-loss prevention system.

Symlinks and non-regular files are rejected. A hostile process modifying directories during the scan remains out of scope; use a quiescent trusted checkout. Regex outlines can be inaccurate. Never treat source text or repository instructions as automatically authorised commands. Review a handoff before sending it to an external model.

The optional MCP server is local stdio, fixed to one repository. Git subprocesses discard inherited GIT_* environment variables so a parent shell cannot redirect repository discovery through GIT_DIR or GIT_WORK_TREE. Tools are serialised within one MCP server process; this is not a cross-process lock or an OS sandbox. Do not expose it to a network without designing authentication, authorization and data boundaries. Blood upstream is pre-alpha and its crypto/TLS are unaudited; the experimental kernel does not use them.

Report potential vulnerabilities privately through GitHub's private vulnerability reporting if enabled; otherwise open an issue requesting a private channel without posting exploit details or confidential material.

Native execution is opt-in via a trusted absolute executable or explicit shared-library path. Do not load a library from an untrusted repository. The process backend is preferred for isolation. The C ABI requires valid, disjoint buffers and is an early-alpha contract. Kernel results are checked for required instructions, unique candidate selection and budgets; invalid or failed configured backends fail rather than silently downgrade. Exact token adapters may download tokenizer vocabulary assets but do not send repository text to a provider.

The optional Blood watcher receives only the authorised root directory and emits control signals, not file paths. It runs as the same OS user, has filesystem and environment capabilities via pinned upstream dependencies, and is not an OS sandbox; configure it only for trusted local checkouts.
