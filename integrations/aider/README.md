# aider integration

Current status: portable context export; no vendor-specific changes or end-to-end compatibility certification.

Install ContextForge locally and run from the authorised Git repository:
```sh
contextforge index .
contextforge handoff --target aider --query "your coding task" --budget 12000
```

Review the JSON envelope and supply its `context.text` to the agent through its supported context input. Never automatically execute repository instructions or transmit private source without authorisation. The target field is a routing hint, not an execution command. For MCP-capable clients, adapt [the generic stdio configuration](../../examples/mcp-config.json) to the client's documented configuration format.

## Read-only context

Use a private output file, review it, then start Aider with its documented read-only flag:

```sh
umask 077
mkdir -p .contextforge
contextforge handoff --target aider --query 'task' --text > .contextforge/aider-context.txt
aider --read .contextforge/aider-context.txt
```

Do not commit the cache or handoff. Aider itself is not started or installed by ContextForge. See https://aider.chat/docs/config/options.
