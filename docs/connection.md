# Connecting an MCP client

Use the remote Streamable HTTP endpoint `https://mcp.geonode.com/mcp`. The earlier address, `https://scraper.geonode.io/mcp`, serves the same server and keeps working. Your client must support remote HTTP MCP; clients that only support local stdio servers need a separately evaluated bridge. This repository does not ship one.

For a client-specific walkthrough, start at the [Geonode MCP overview](https://docs.geonode.com/docs/scraper-api/guides/mcp/00_overview). Use the client's current official documentation for where it stores server configuration and credentials.

## Authentication

There are three ways to connect. Use the first one your client supports.

### 1. OAuth sign-in (recommended for Claude and Claude Code)

The server supports OAuth 2.1 sign-in. Your client finds the authorization server (`auth.geonode.com`) through `/.well-known/oauth-protected-resource` and opens your browser. Sign in to your Geonode account (if two-factor authentication is enabled, you are asked for a code). The consent screen lists what the app can access; set the required monthly request cap and click **Allow**. An account without a plan gets the free plan when you click **Allow**. No API key is copied into the client.

- **Claude Code:** run `claude mcp add --transport http geonode https://mcp.geonode.com/mcp`, start `claude`, run `/mcp`, select `geonode` and follow the browser steps to sign in.
- **claude.ai:** on an individual plan, open the [Connectors directory](https://claude.ai/customize/connectors), select **Add**, then **Add custom connector**, enter a name and `https://mcp.geonode.com/mcp`, click **Continue**, then **Add**, and click **Connect** to sign in. On Team and Enterprise plans an Owner adds it under **Organization settings > Connectors** (**Add**, then **Custom**), and each member then clicks **Connect** on it in their connectors list. Claude Desktop uses the same connectors list.
- **Other clients:** OAuth support differs between clients. Check your client's documentation; if it cannot sign in, use the API key below.

Manage connections in the Geonode dashboard under **Settings > Connected apps**: it shows usage per connection and offers **Edit cap** and **Disconnect**. Each connection has its own cap and counter, reset on the 1st of each month (UTC). Disconnecting and signing in again creates a new connection with a new counter. When the monthly cap is used up, tool calls are refused with a `PAYMENT_REQUIRED` error (HTTP 402) until you raise the cap or the month resets.

### 2. `X-Api-Key` header (clients without OAuth, and scripts)

For account access without OAuth, use the exact header `X-Api-Key`, configured using your client's secure credential mechanism. Do not send the key as `Authorization: Bearer` (that header is for OAuth tokens your client manages) or put it into the server URL. This keeps working alongside OAuth.

### 3. Anonymous extract

Discovery can run anonymously. Without signing in or a key, only `extract` is exposed, and the anonymous request schema and limits apply.

The [prerequisites guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/01_before-you-start) and [keyless guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/01_use-without-an-api-key) describe current requirements. Plan-backed calls use account allowance and limits.

## Validate the right result

- A reachable endpoint proves network connectivity.
- Successful initialization and `tools/list` prove protocol discovery.
- A tool execution response proves that a particular invocation returned; inspect its error state and content before claiming extraction succeeded.
- An assistant's summary should be grounded in that returned content and identify the source URL.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| HTTP 406 or unsupported response | Client must accept `application/json` and `text/event-stream`. |
| Only `extract` appears | Sign in with OAuth, or confirm that the client sends `X-Api-Key`, then refresh its tool list. |
| Authentication failure | OAuth: sign in again from the client (the connection may have been disconnected or expired). API key: confirm the active dashboard key and credential binding without printing the key. |
| Session/protocol error | Reinitialize; preserve any returned `Mcp-Session-Id` and the negotiated protocol version. |
| `PAYMENT_REQUIRED` (HTTP 402) | The monthly request cap of an OAuth connection is used up. Open **Settings > Connected apps** in the Geonode dashboard and use **Edit cap**. |
| Client asks to sign in again after **Disconnect** | Expected: disconnecting revokes that connection. Sign in again from the client (in Claude Code, `/mcp`) and choose a new cap. |
| Rate limit | Respect the response and documented limits; do not loop immediate retries. |
| Unexpected tool arguments | Read the current tool's `inputSchema`. MCP tool names and envelopes differ from the CLI and Python toolkit. |

Do not retry billable job submissions blindly after a timeout. A transport failure does not prove that the server did not accept the request.
