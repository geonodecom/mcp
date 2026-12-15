# Geonode MCP recipe for the Claude Agent SDK

`agent_sdk_mcp.py` connects an agent built with the [Claude Agent SDK](https://pypi.org/project/claude-agent-sdk/) (Python) to the hosted Geonode MCP server `https://mcp.geonode.com/mcp`.

The SDK starts Claude Code as a child process on your machine, and that process calls Geonode. The Geonode key goes only from your machine to Geonode.

The recipe:
- sends the Geonode API key in the `X-Api-Key` header, read from the environment;
- gives the agent every Geonode tool and runs them without asking (`allowed_tools=["mcp__geonode__*"]`); built-in tools such as Bash and WebFetch are off (`tools=[]`);
- checks the result in code: the Geonode tools are listed, page text arrived, a wrong key gives a 401 tool error.

To limit what the agent may do, list fewer tools in `allowed_tools` (for example `["mcp__geonode__extract", "mcp__geonode__job"]`) or pass a `can_use_tool` callback that approves each call in your code.

## Run

You need your own Anthropic API key and your own Geonode API key.

```bash
cd examples/claude
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...   # Anthropic API key
export GEONODE_API_KEY=...     # Geonode API key
python agent_sdk_mcp.py
```

The `claude-agent-sdk` wheel bundles the Claude Code CLI; no separate install is needed.

Cost of one full run: 2 short agent runs on the SDK's default model and 1 Geonode extract request of example.com, billed on your Geonode plan.

## Limitations

1. **A wrong or missing key shows up only on a call.** The tool list is public, so the session connects and lists tools with any key. A wrong key makes each call return a tool error `401` (`UNAUTHORIZED`, "Invalid API key"); no exception is raised, and the model writes an answer anyway. Check the tool result, not the text.
2. **Without a key only `extract` works.** The other tools answer `FORBIDDEN` with a link to get a key.
3. **Long jobs return a job ID.** `crawl`, `batch` and async `extract` return at once with a job ID; the model checks status with `job`, one agent turn per check. Raise `max_turns` for large jobs.
4. **`setting_sources=[]` and `strict_mcp_config=True`** keep the settings, plugins and MCP servers of the local Claude Code install out of the agent. Drop them only if you want those.
5. **No recipe for the Messages API MCP connector.** That connector sends credentials only as `Authorization: Bearer`, and the Geonode MCP server accepts a Bearer value only as an OAuth access token, not as an API key. With an API key, use this Agent SDK recipe.

## Verified run

- Date: 2026-12-15 19:01 UTC, fresh venv installed only from `requirements.txt`, Python 3.12.3, Linux.
- Versions: claude-agent-sdk 0.2.190 (bundled Claude Code 2.1.337). Model: SDK default.
- Auth for Claude: the machine's Claude Code login, no `ANTHROPIC_API_KEY` set; the code is the same with an API key.
- Server: https://mcp.geonode.com/mcp (production).

```
OK tools: 16
OK extract: I pulled https://example.com as markdown (HTTP 200, 1 token charged). The page title is "Example Dom
OK wrong key: tool error 401
exit=0
```
