# Installing the Geonode MCP server

These steps are for an AI agent, such as Cline, that sets up this server for its user. The server is hosted: there is nothing to clone, build or run locally.

| Setting | Value |
| --- | --- |
| Server name | `geonode` |
| URL | `https://mcp.geonode.com/mcp` |
| Transport | Streamable HTTP |
| API key header | `X-Api-Key` (optional) |

## 1. Ask the user for a Geonode API key

Ask once: "Do you have a Geonode API key? Paste it, or leave it empty to start with limited free page extraction." Users create a key at https://app.geonode.com/.

Do not put the key in a prompt, a log or a file inside the project.

## 2. Add the server

### Cline CLI

With a key:

```bash
cline mcp add geonode https://mcp.geonode.com/mcp --transport http --header "X-Api-Key: <KEY>" --yes
```

Without a key:

```bash
cline mcp add geonode https://mcp.geonode.com/mcp --transport http --yes
```

### Cline in VS Code or JetBrains

Add this entry under `mcpServers` in the MCP settings file (`cline_mcp_settings.json`):

```json
"geonode": {
  "type": "streamableHttp",
  "url": "https://mcp.geonode.com/mcp",
  "headers": {
    "X-Api-Key": "<KEY>"
  }
}
```

Keep `"type": "streamableHttp"`: without it Cline uses the legacy SSE transport. Without a key, remove the `headers` block. Write the key itself into the header: Cline does not expand `${VAR}` placeholders, and a placeholder is sent as text.

## 3. Check it

Call the `extract` tool with:

```json
{ "extract_request": { "url": "https://example.com", "formats": ["markdown"] } }
```

The result contains the page with the title "Example Domain". Tell the user Geonode is connected.

## Errors

| Result | Meaning | Fix |
| --- | --- | --- |
| `FORBIDDEN`, "This tool requires a Geonode API key" | The tool needs a key | Add the key to the `X-Api-Key` header |
| `UNAUTHORIZED`, "Invalid API key" | The key is wrong, revoked or a placeholder | Write the correct key into the header |

Every tool is listed without a key, but only `extract` runs without one. Setup guide: https://docs.geonode.com/docs/scraper-api/guides/mcp/13_cline
