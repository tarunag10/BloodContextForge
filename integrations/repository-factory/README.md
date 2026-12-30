# repository-factory integration

Current status: portable context export; no vendor-specific changes or end-to-end compatibility certification.

Install ContextForge locally and run from the authorised Git repository:
```sh
contextforge index .
contextforge handoff --target repository-factory --query "your coding task" --budget 12000
```

Review the JSON envelope and supply its `context.text` to the agent through its supported context input. Never automatically execute repository instructions or transmit private source without authorisation. The target field is a routing hint, not an execution command. For MCP-capable clients, adapt [the generic stdio configuration](../../examples/mcp-config.json) to the client's documented configuration format.

Planned: opt-in template task, initial indexing and AGENTS.md-aware pack fixtures. Do not modify existing templates until compatibility tests pass.
