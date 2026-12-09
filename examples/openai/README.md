# Geonode MCP recipes for OpenAI

Two runnable recipes against the hosted Geonode MCP server `https://mcp.geonode.com/mcp`:

| File | What calls Geonode | Use when |
|---|---|---|
| `responses_mcp.py` | OpenAI's servers, from a plain Responses API call | You call the OpenAI API yourself, no agent framework |
| `agents_sdk_mcp.py` | hosted: OpenAI's servers; local: your process | You build an agent with the OpenAI Agents SDK |

Both recipes:
- send the Geonode API key in the `X-Api-Key` header, read from the environment;
- expose only `extract` and `job` (tool allowlist);
- ask your code to approve every tool call; the example approves `extract` only for `example.com` and rejects anything else;
- check the result in code: page text arrived, a disallowed site was rejected, a wrong key gives a 401 tool error.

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

Cost of one full run: about 15 short model calls (a few cents) and 4 Geonode extract requests of example.com, billed on your Geonode plan.

## Limitations to state in the docs

1. **A wrong or missing key does not raise an exception.** The tool list still loads (it is public), the call comes back as a tool error `401: Invalid API key`, and the model writes an answer anyway, sometimes from its own memory. Check `mcp_call.error` (Responses) or the tool output (Agents SDK) instead of trusting the text.
2. **Local mode needs a longer timeout.** The SDK waits 5 s for a tool result by default; extraction with JavaScript rendering takes 10–60 s. Set `client_session_timeout_seconds=120`.
3. **A call the client gave up on still runs and is billed.** Until it ends it counts toward the plan's concurrent request limit, so a quick retry can get `RATE_LIMITED` (`retryable: true`).
4. **Polling long jobs costs agent turns.** `crawl`, `batch` and async `extract` return a job ID; each status check is one turn. Raise `max_turns` (default 10).
5. **Hosted mode sends the Geonode key through OpenAI.** Use local mode if the key must stay on your machines.

## Verified run

- Date: 2026-12-09 12:55 UTC, fresh venv, Python 3.12.3.
- Versions: openai 3.66.0, openai-agents 0.26.2, mcp 2.3.0. Model: gpt-5.1 (Responses recipe), SDK default (Agents SDK recipe).
- Server: https://mcp.geonode.com/mcp (production), MCP_VERSION 1.0.1.

```
== responses_mcp.py
approvals: [('extract', True)]
OK extract: The page's main heading is:
approvals: [('extract', False)]
OK rejected host: BLOCKED
approvals: [('extract', True)]
OK wrong key: tool error 401
exit=0
== agents_sdk_mcp.py
OK hosted extract: "This domain is for use in documentation examples without needing permission."
OK hosted rejected host: BLOCKED
OK hosted wrong key: tool error 401
OK local extract: This domain is for use in documentation examples without needing permission.
OK local rejected host: BLOCKED
OK local wrong key: tool error 401
exit=0
```
