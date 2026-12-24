# Geonode MCP recipe for Google ADK

**[Try Geonode for free](https://geonode.com)** · [Google ADK setup guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/10_code-recipes#google-adk) · [Geonode API docs](https://docs.geonode.com/docs/scraper-api)

`adk_mcp.py` connects an [Agent Development Kit](https://adk.dev/) agent to the hosted Geonode MCP server `https://mcp.geonode.com/mcp`. It:
- sends the Geonode API key in the `X-Api-Key` header, read from the environment; your process calls Geonode, so the key stays on your machine;
- gives the agent every Geonode tool;
- checks the result in code: the Geonode tools are listed, page text arrived, a wrong key gives an `UNAUTHORIZED` tool error.

The model is Gemini by default. Set `MODEL` to a LiteLLM name such as `openai/gpt-5.4-mini` to use another provider.

To give the agent fewer tools, pass `tool_filter=["extract", "job"]` to `McpToolset`.

## Run

```bash
cd examples/google-adk
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export GEONODE_API_KEY=...     # Geonode API key
export GOOGLE_API_KEY=...      # Gemini API key
python adk_mcp.py
```

Cost of one full run: a few short model calls and about 1 billed Geonode extract request of example.com.

## Limitations

1. **A wrong key does not raise an exception.** The tool list still loads (it is public), the call comes back as a tool error `UNAUTHORIZED` "Invalid API key", and the model writes an answer anyway. Check the tool output instead of trusting the text.
2. **A call the client gave up on still runs and is billed.** Until it ends it counts toward the plan's concurrent request limit, so a quick retry can get `RATE_LIMITED`; its `retry_after_seconds` says how long to wait.
3. **Long jobs take several agent steps.** `crawl`, `batch` and async `extract` return a job ID; the agent checks its status with a separate tool call.

## Verified run

- Date: 2026-12-24 12:51 UTC, fresh venv installed only from `requirements.txt`, Python 3.12.3.
- Versions: google-adk 2.17.1, litellm 1.106.2. Models: `gemini-flash-lite-latest` and `gemini-3-flash-preview` (both passed); `openai/gpt-5.4-mini` through LiteLLM passed at 11:22 UTC. `gemini-flash-latest` returned 503 (high demand) from the Gemini API during this run.
- Server: https://mcp.geonode.com/mcp (production).

```
OK tools listed
OK extract: Here is the extracted markdown from https://example.com: (page text follows)
OK wrong key: tool error UNAUTHORIZED
exit=0
```
