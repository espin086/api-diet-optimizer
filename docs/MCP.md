# MCP server

The `mcp` extra runs stigler as an MCP server over stdio, so Claude or another assistant can solve
diet problems with the same functions the CLI and the HTTP API call. It needs no API key.

| Tool | Does |
|---|---|
| `optimize_diet` | Solve an `OptimizationRequest`; returns the `OptimizationResult` ([API.md](API.md)) |
| `list_nutrients` | The 19 nutrients with the unit each value must use |
| `example_request` | A complete, feasible request for the assistant to adapt |

The server also sends instructions telling the assistant to check units first and what
`infeasible` means. A bad request comes back as a tool error, not a crash. Settings
(`STIGLER_TIME_LIMIT`, `STIGLER_MAX_FOODS`) apply here too. Try asking: "Using stigler, find the
cheapest day of eating from these foods and prices that meets the adult DRIs."

A one-step install for Claude Desktop, with secure prompts for any future API key, is tracked in
[#11](https://github.com/espin086/api-diet-optimizer/issues/11). Until then use the commands below.

## Run it

```bash
uvx --from "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer" stigler mcp
```

The server speaks JSON-RPC on stdout, so nothing else is written there. Logs go to stderr.
Without the extra the command exits 3 and prints the install lines for uv and pip.

## Claude Code

```bash
claude mcp add stigler -- uvx --from "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer" stigler mcp
```

Or in `.mcp.json`:

```json
{
  "mcpServers": {
    "stigler": {
      "command": "uvx",
      "args": ["--from", "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer", "stigler", "mcp"]
    }
  }
}
```

## Claude Desktop

In Settings, Developer, Edit Config, add to `claude_desktop_config.json` and restart Claude:

```json
{
  "mcpServers": {
    "stigler": {
      "command": "uvx",
      "args": ["--from", "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer", "stigler", "mcp"]
    }
  }
}
```

`uvx` must be on the path Claude Desktop sees; if it is not, give its full path as `command`.

## Codex

In `~/.codex/config.toml`:

```toml
[mcp_servers.stigler]
command = "uvx"
args = ["--from", "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer", "stigler", "mcp"]
```

## Check it

```bash
claude mcp list
```

The server should show as connected with the three tools above. From a checkout,
`uv run pytest tests/mcp_server -q` runs the in-process and stdio tests.
