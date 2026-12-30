# Examples
The MCP config is a generic stdio configuration shape. Use your client's documented settings format, absolute executable path and authorised repository directory.

For agent handoff:
```sh
contextforge --root /path/to/repo handoff --target generic --query "fix authentication" --budget 12000
```
Review the output before passing it to an agent, particularly if it contains confidential source.
