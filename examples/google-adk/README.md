# Geonode MCP recipe for Google ADK

**[Try Geonode for free](https://geonode.com)** · [MCP setup guide](https://docs.geonode.com/docs/scraper-api/guides/mcp/00_overview) · [Geonode API docs](https://docs.geonode.com/docs/scraper-api)

`adk_mcp.py` connects an [Agent Development Kit](https://google.github.io/adk-docs/) agent to the hosted Geonode MCP server `https://mcp.geonode.com/mcp`. It:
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

Cost of one full run: a few short model calls and 2 Geonode extract requests of example.com, billed on your Geonode plan.

## Limitations

1. **A wrong or missing key does not raise an exception.** The tool list still loads (it is public), the call comes back as a tool error `UNAUTHORIZED` "Invalid API key", and the model writes an answer anyway. Check the tool output instead of trusting the text.
2. **A call the client gave up on still runs and is billed.** Until it ends it counts toward the plan's concurrent request limit, so a quick retry can get `RATE_LIMITED` (`retryable: true`).
3. **Long jobs take several agent steps.** `crawl`, `batch` and async `extract` return a job ID; the agent checks its status with a separate tool call.

## Verified run

- Date: 2026-12-24 11:10 UTC, fresh venv installed only from `requirements.txt`, Python 3.12.3.
- Versions: google-adk 2.17.1, litellm 1.115.0. Model: `openai/gpt-5.4-mini` through LiteLLM. The Gemini default was not run.
- Server: https://mcp.geonode.com/mcp (production).

```
OK tools: 16
OK extract: Here is the markdown from https://example.com:  ```markdown --- meta-viewport: width=device-width,in
OK wrong key: tool error UNAUTHORIZED
exit=0
```
