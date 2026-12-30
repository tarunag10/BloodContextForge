# claude-code integration

Current status: portable context export; no vendor-specific changes or end-to-end compatibility certification.

Install ContextForge locally and run from the authorised Git repository:
```sh
contextforge index .
contextforge handoff --target claude-code --query "your coding task" --budget 12000
```

Review the JSON envelope and supply its `context.text` to the agent through its supported context input. Never automatically execute repository instructions or transmit private source without authorisation. The target field is a routing hint, not an execution command. For MCP-capable clients, adapt [the generic stdio configuration](../../examples/mcp-config.json) to the client's documented configuration format.

## Reviewable MCP configuration

Run `contextforge agent-config --target claude-code` from the authorised working tree. Merge the printed configuration fragment into the client configuration manually after review. The executable path points to the active Python environment; install the MCP extra there. No existing configuration is overwritten.
