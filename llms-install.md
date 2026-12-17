# Installing the Geonode MCP server

These steps are for an AI agent, such as Cline, that sets up this server for its user. The server is hosted: there is nothing to clone, build or run locally.

[Try Geonode for free](https://app.geonode.com/signup) · [Cline setup guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/13_cline)

| Setting | Value |
| --- | --- |
| Server name | `geonode` |
| URL | `https://mcp.geonode.com/mcp` |
| Transport | Streamable HTTP |
| API key header | `X-Api-Key` (optional) |

## Keep the key out of the conversation

Never ask the user to paste a Geonode API key into the chat, and never pass it as the `api_key` tool argument. Add the server with a `<KEY>` placeholder and let the user put the key in themselves. Cline does not expand `${VAR}` placeholders, so the key must be written into the header as is. It is then stored in plain text in Cline's settings file: tell the user not to commit or share that file.

## 1. Add the server

### Cline CLI

Without a key (limited free page extraction):

```bash
cline mcp add geonode https://mcp.geonode.com/mcp --transport http --yes
```

With a key, give the user this command to run themselves, replacing `<KEY>`:

```bash
cline mcp add geonode https://mcp.geonode.com/mcp --transport http --header "X-Api-Key: <KEY>" --yes
```

### Cline in VS Code or JetBrains

Add only this entry inside the existing `mcpServers` object of the MCP settings file (`cline_mcp_settings.json`), keeping any other servers:

```json
"geonode": {
  "type": "streamableHttp",
  "url": "https://mcp.geonode.com/mcp",
  "headers": {
    "X-Api-Key": "<KEY>"
  }
}
```

Keep `"type": "streamableHttp"`: without it Cline uses the legacy SSE transport. Without a key, remove the `headers` block; otherwise ask the user to replace `<KEY>` with their key, which they create at https://app.geonode.com/.

## 2. Check it once

Call the `extract` tool once with:

```json
{ "extract_request": { "url": "https://example.com", "formats": ["markdown"] } }
```

The result contains the page with the title "Example Domain". Tell the user Geonode is connected. With a key this is a real request on the user's plan: if it fails, report the error and do not repeat it.

## Errors

| Result | Meaning | What to do |
| --- | --- | --- |
| `FORBIDDEN`, "This tool requires a Geonode API key" | The tool needs a key | Ask the user to add their key to the `X-Api-Key` header |
| `UNAUTHORIZED`, "Invalid API key" | The key is wrong, revoked or a placeholder | Ask the user to write the correct key into the header |
| `RATE_LIMITED` | Another call is running on the free plan, or the daily allowance is used up | Wait the `retry_after_seconds` it gives before one more call; if that is hours, tell the user instead of waiting |

Every tool is listed without a key, but only `extract` runs without one.
