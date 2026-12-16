# Geonode MCP recipes for OpenAI

**[Try Geonode for free](https://app.geonode.com/sign-up)** · [MCP setup guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/00_overview) · [Geonode API docs](https://docs.geonode.com/docs/scraper-api)

Two runnable recipes against the hosted Geonode MCP server `https://mcp.geonode.com/mcp`:

| File | What calls Geonode | Use when |
|---|---|---|
| `responses_mcp.py` | OpenAI's servers, from a plain Responses API call | You call the OpenAI API yourself, no agent framework |
| `agents_sdk_mcp.py` | hosted: OpenAI's servers; local: your process | You build an agent with the OpenAI Agents SDK |

Both recipes:
- send the Geonode API key in the `X-Api-Key` header, read from the environment;
- give the model every Geonode tool;
- ask your code to approve every tool call; the example approves and logs each call, so put your own rule in `approve()` / `allowed()` (for example, which sites may be fetched);
- check the result in code: the Geonode tools are listed, page text arrived, a wrong key gives a 401 tool error.

To show the model fewer tools, add `"allowed_tools": ["extract", "job"]` to the MCP tool config (hosted) or `tool_filter=create_static_tool_filter(allowed_tool_names=[...])` (local).

## Run

```bash
cd examples/openai
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=...      # OpenAI API key
export GEONODE_API_KEY=...     # Geonode API key
python responses_mcp.py
python agents_sdk_mcp.py
```

Cost of one full run: about 10 short model calls (a few cents) and 3 Geonode extract requests of example.com, billed on your Geonode plan.

## Limitations

1. **A wrong or missing key does not raise an exception.** The tool list still loads (it is public), the call comes back as a tool error `UNAUTHORIZED` "Invalid API key" (HTTP 401), and the model writes an answer anyway, sometimes from its own memory. Check `mcp_call.error` (Responses) or the tool output (Agents SDK) instead of trusting the text.
2. **Local mode needs a longer timeout.** The SDK waits 5 s for a tool result by default; extraction with JavaScript rendering takes 10–60 s. Set `client_session_timeout_seconds=120`.
3. **A call the client gave up on still runs and is billed.** Until it ends it counts toward the plan's concurrent request limit, so a quick retry can get `RATE_LIMITED` (`retryable: true`).
4. **Polling long jobs costs agent turns.** `crawl`, `batch` and async `extract` return a job ID; each status check is one turn. Raise `max_turns` (default 10).
5. **Hosted mode sends the Geonode key through OpenAI.** Use local mode if the key must stay on your machines.

## Verified run

- Date: 2026-12-15 19:20 UTC, fresh venv installed only from `requirements.txt`, Python 3.12.3.
- Versions: openai 3.66.0, openai-agents 0.26.2, mcp 2.3.0. Model: gpt-5.1 (Responses recipe), SDK default (Agents SDK recipe).
- Server: https://mcp.geonode.com/mcp (production).

```
== responses_mcp.py
approvals: [('extract', True)]
OK extract: Here's the extracted markdown (truncated to the meaningful content):
OK tools: 16
approvals: [('extract', True)]
OK wrong key: tool error 401
exit=0
== agents_sdk_mcp.py
approve: extract
OK hosted extract: "This domain is for use in documentation examples without needing permission."
approve: extract
OK hosted wrong key: tool error 401
approve: extract
OK local extract: Extracted markdown:  > This domain is for use in documentation examples without needing perm
approve: extract
OK local wrong key: tool error 401
exit=0
```
